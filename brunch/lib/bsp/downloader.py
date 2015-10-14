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
"""Class to download a BSP."""

import os
import shutil
import sys
import tempfile

import manifest_reader
import status
from tools import bdk_root
from tools import popen

BSP_LICENSE_FILE_NAME = 'license.txt'

class Downloader(object):
  """Download a BSP"""

  def _Download(self, packages, tmp_dir, popener=popen.Popener()):
    """Downloads a set of packages to a temporary directory.

    Args:
      packages - the packages to download. Each should be a dictionary with
                 keys repo, branch, hash, and path. The first three specify
                 a git repo and branch to checkout (and hash to confirm
                 revision), and path specifies where this packge should
                 ultimately end up, relative to top of tree.

    Returns:
      A dictionary mapping tmp_dir -> destination_dir, where tmp_dir is the
    path to the temporary dir the package was downloaded to, and destination_dir
    is the path to the directory the package should end up in.
      None if the download fails.
    """
    package_map = {}

    top_of_tree = bdk_root.BDKRoot()

    for package in packages:
      name = package["name"]
      repo = package["repo"]
      branch = package["branch"]
      branch_hash = package["hash"]
      relative_dest = package["path"]
      dest = os.path.join(top_of_tree, relative_dest)

      # Check if the package is already downloaded and up to date.
      package_status = status.CheckPackageStatus(dest, branch, branch_hash)
      if package_status == status.INSTALLED:
        print "Package \"{0}\" is already installed and up to date.".format(
          name)
        continue
      elif package_status == status.INVALID:
        print ("Installed package \"{0}\" is not a repo at "
               "correct revision {1}.").format(name, branch_hash)
        return None

      # Clone to the temp directory.
      print "Downloading package \"{0}\"...".format(name)
      tmp_subdir = os.path.join(tmp_dir, relative_dest)
      clone_process = popener.PopenPiped(["git", "clone",
                                          "--depth=1",
                                          "--branch=" + branch,
                                          repo,
                                          tmp_subdir])
      (out, err) = clone_process.communicate()
      if clone_process.returncode:
        print "Trouble downloading package from", repo
        return None

      # Check that the correct revision was downloaded
      package_status = status.CheckPackageStatus(tmp_subdir, branch, branch_hash)
      if package_status == status.INVALID:
        print ("Remote package \"{0}\" is not at "
               "correct revision {1}.").format(name, branch_hash)
        return None

      # Confirm the license, if there is one.
      license_file = os.path.join(tmp_subdir, BSP_LICENSE_FILE_NAME)
      if os.path.isfile(license_file):
        print "Remote package \"{0}\" contains a license:".format(name)
        with open(license_file) as f:
          print f.read()
        confirmed = None
        while confirmed is None:
          choice = raw_input('Do you accept this license (Y/N)? ')
          if choice == 'Y':
            confirmed = True
          elif choice == 'N':
            confirmed = False
        if not confirmed:
          print "You must agree to all licenses to use a BSP."
          return None

      # Add the newly downloaded directory to the directory mapping
      package_map[tmp_subdir] = dest

    return package_map

  def _CopyPackagesFromTmp(self, package_map):
    """Copies a set of packages from temporary directories to their destinations.

    Args:
      package_map - A dictionary mapping tmp_dir -> destination_dir.
                    destination_dir is relative to top of BDK tree.
    """
    copies = []
    for (tmp_subdir, dest_dir) in package_map.iteritems():
      copy_fail_reason = None

      try:
        shutil.copytree(tmp_subdir, dest_dir)
      except OSError as e:
        copy_fail_reason = e.strerror

      if copy_fail_reason:
        for copy in copies:
          shutil.rmtree(copy)
        print ("Trouble copying package to " + dest_dir +
               " - " + copy_fail_reason)
        return 1

      copies.append(dest_dir)

    return 0

  def Download(self, device):
    """Downloads all packages for a device BSP.

    Args:
      device - the short name of the device to download the BSP for.

    Returns:
      0 if successful, 1 otherwise.
    """

    manifest = manifest_reader.Read()

    if device not in manifest:
      print "Unrecognized device name:", device
      return 1

    print "Installing packages for {0}.".format(device)

    packages = manifest[device]["packages"]

    # Two phase download, so downloading can appear atomic
    # and doesn't mess up the actual tree if it fails.
    result = 1
    tmp_dir = tempfile.mkdtemp()
    package_map = self._Download(packages, tmp_dir)
    if package_map is not None:
      result = self._CopyPackagesFromTmp(package_map)

    print "Cleaning up..."
    shutil.rmtree(tmp_dir)

    if not result:
      print ("Successfully installed all packages for {0}.").format(device)
    return result
