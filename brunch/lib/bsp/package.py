#
# Copyright (C) 2015 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""Provides a class for BSP packages.

Also includes a JSON hook function to decode packages into
Package objects.
"""

import hashlib
import os
import shutil
import sys
import uuid

import status
from tools import popen

PACKAGE_KEY_TYPE = 'package_type'
PACKAGE_KEY_NAME = 'name'
PACKAGE_KEY_PATH = 'path'
PACKAGE_KEY_SUBDIR = 'subdir'
PACKAGE_KEY_REMOTE = 'remote'
PACKAGE_KEY_VERSION = 'version'
PACKAGE_KEY_LICENSES = 'licenses'

GIT_PACKAGE_TYPE = 'git'
TAR_PACKAGE_TYPE = 'tar'

class Package(object):
  """Class for packages.

  Attributes:
    name - the name of the package.
    path - the path, relative to installation root, where this package belongs.
    subdir - the subdir of the remote package to extract.
    remote - the remote location of the package.
    version - the version of the package.
    licenses - the names of license files
  """

  # Should all be given in lower() form, so the check can be case insensitive.
  LICENSE_FILE_NAMES = ['license', 'license.txt']

  def __init__(self, package_type, name, path, subdir, remote, version, licenses,
               popener=popen.Popener()):
    if (package_type != GIT_PACKAGE_TYPE and
        package_type != TAR_PACKAGE_TYPE):
      raise ValueError("Package type must be either %s or %s." %
                       (GIT_PACKAGE_TYPE, TAR_PACKAGE_TYPE))
    self._type = package_type
    self.name = name
    self.path = path
    self.subdir = subdir
    self.remote = remote
    self.version = version
    self.licenses = licenses
    self._popener = popener

  def _DownloadGit(self, download_dir):
    """Download a Git repo. See Download."""
    # Setup. Break down version into branch + hash
    # Use rsplit for the off chance ':' is part of the branch name.
    (branch, branch_hash) = self.version.rsplit(':', 1)

    # Clone the repo.
    clone_process = self._popener.PopenPiped(["git", "clone",
                                              "--depth=1",
                                              "--branch=" + branch,
                                              self.remote,
                                              download_dir])
    (out, err) = clone_process.communicate()
    if clone_process.returncode:
      print "Trouble downloading package from", self.remote
      return status.NOT_INSTALLED

    # Check that the correct revision was downloaded.
    git_dir = os.path.join(download_dir, ".git")
    hash_check_process = self._popener.PopenPiped(["git",
                                                   "--git-dir=" + git_dir,
                                                   "rev-parse",
                                                   branch])
    (out, err) = hash_check_process.communicate()
    if hash_check_process.returncode:
      return status.INVALID
    elif not out.startswith(branch_hash):
      return status.INCORRECT_VERSION

    # Done. Clean up and return
    shutil.rmtree(git_dir)
    return status.INSTALLED

  def _DownloadTar(self, download_dir):
    """Download a tarball. See Download."""
    # Setup.
    tarball_file = os.path.join(download_dir, "tarball.tar.gz")

    # Download the tarball.
    fetch_process = self._popener.PopenPiped(["curl",
                                              "-o", tarball_file,
                                              self.remote])
    (out, err) = fetch_process.communicate()
    if fetch_process.returncode:
      print "Trouble downloading package from", self.remote
      return status.NOT_INSTALLED

    # Unzip the tarball.
    unzip_process = self._popener.PopenPiped(["tar", "-C", download_dir,
                                              "-xzf", tarball_file])
    (out, err) = unzip_process.communicate()
    if unzip_process.returncode:
      print "Trouble unzipping package from", self.remote
      return status.NOT_INSTALLED

    # Check status by using a checksum
    with open(tarball_file) as tar:
      tar_hash = hashlib.sha256(tar.read()).hexdigest()
    if not tar_hash.startswith(self.version):
      return status.INCORRECT_VERSION

    # Clean up and return.
    os.remove(tarball_file)
    return status.INSTALLED

  def Download(self, download_dir):
    """Downloads the package files to the given directory.

    Note that this function downloads all files in the package,
    not only the specified package subdir. Use package.Extract
    after downloading to extract the specified subdir to a BDK.

    Args:
      download_dir - the root dir to download to. Should exist and be empty.

    Returns:
      status.INSTALLED if download succeeds and is the correct version.
      status.INCORRECT_VERSION if download succeeds but is the wrong version.
      status.NOT_INSTALLED if download fails.
      status.INVALID if other complications occur.
    """
    if self._type == GIT_PACKAGE_TYPE:
      return self._DownloadGit(download_dir)
    elif self._type == TAR_PACKAGE_TYPE:
      return self._DownloadTar(download_dir)
    else:
      # Shouldn't hit this unless the user was manipulating private variables.
      raise ValueError("Package type must be either %s or %s." %
                       (GIT_PACKAGE_TYPE, TAR_PACKAGE_TYPE))

  def CheckLicenses(self, download_dir, auto_accept=False):
    """Confirms user acceptance of licenses in a downloaded package.

    Recursively checks for "license[.txt]" (case insensitive) files
    from self.subdir downwards.

    Args:
      download_dir - the directory where the downloaded package resides
      auto_accept - Boolean. True to accept all licenses.

    Returns:
      True if all licenses are agreed to, False otherwise.
    """
    # Find all license files.
    license_root = os.path.join(download_dir, self.subdir)
    licenses = []
    for (path, _, files) in os.walk(license_root):
      for filename in files:
        if filename in self.licenses or filename.lower() in self.LICENSE_FILE_NAMES:
          licenses.append(os.path.join(path, filename))

    for license in licenses:
      # Print the license for the user to read.
      print 'Remote package "{0}" contains a license {1}:'.format(self.name,
                                                                  os.path.relpath(license,
                                                                                  license_root))
      with open(license) as f:
        print f.read()

      # Get confirmation.
      confirmed = auto_accept or None
      while confirmed is None:
        print 'Do you accept this license (Y/n)? '
        sys.stdout.flush()
        choice = sys.stdin.readline().strip().upper()
        if not choice or choice == 'Y':
          confirmed = True
        elif choice == 'N':
          confirmed = False

      # All licenses must be accepted to return True.
      if not confirmed:
        return False

    # All licenses have been accepted.
    return True

  def Extract(self, download_dir, install_root):
    """Extracts the package from a download to a BDK instance.

    Extracts only the specified subdir of the package (self.subdir).

    Args:
      download_dir - the directory where the downloaded package resides.
      install_root - the root directory of the BDK to install into.

    Returns:
      True if the extraction succeeds.
      False otherwise.
    """
    copy_result = True
    try:
      shutil.copytree(os.path.join(download_dir, self.subdir),
                      os.path.join(install_root, self.path))
    except shutil.Error:
      copy_result = False

    return copy_result

  def Status(self, install_root):
    """Checks the installation status of a package.

    Assumes that if a package's folder is present, the correct version
    is there.

    Args:
      install_root - the root dir of the BDK to check installation in.

    Returns:
      status.INSTALLED if if the package's directory exists.
      status.NOT_INSTALLED if it doesn't.
    """
    directory = os.path.join(install_root, self.path)
    if not os.path.isdir(directory):
      return status.NOT_INSTALLED
    else:
      return status.INSTALLED

  def Uninstall(self, install_root):
    """Uninstalls a package from a given BDK instance.

    Args:
      install_root - the root dir of the BDK to uninstall this package from.
    """
    directory = os.path.join(install_root, self.path)
    if os.path.isdir(directory):
      shutil.rmtree(directory)

def AsPackage(dic):
  """Object hook to deserialize packages from JSON"""
  if dic.has_key(PACKAGE_KEY_TYPE):
    return Package(dic[PACKAGE_KEY_TYPE],
                   dic[PACKAGE_KEY_NAME],
                   dic[PACKAGE_KEY_PATH],
                   dic[PACKAGE_KEY_SUBDIR],
                   dic[PACKAGE_KEY_REMOTE],
                   dic[PACKAGE_KEY_VERSION],
                   dic[PACKAGE_KEY_LICENSES])
  else:
    return dic
