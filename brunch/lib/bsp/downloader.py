#
# Copyright (C) 2015 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the 'License');
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an 'AS IS' BASIS,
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
from core import util

class Downloader(object):
  """Download a BSP"""

  def _CheckLicense(self, package, package_dir):
    license_file = os.path.join(package_dir, package.LICENSE_FILE_NAME)
    confirmed = True
    if os.path.isfile(license_file):
      print 'Remote package "{0}" contains a license:'.format(package.name)
      confirmed = None
      with open(license_file) as f:
        print f.read()
      while confirmed is None:
        print 'Do you accept this license (Y/n)? '
        sys.stdout.flush()
        choice = sys.stdin.readline().strip().upper()
        if not choice or choice == 'Y':
          confirmed = True
        elif choice == 'N':
          confirmed = False

    if not confirmed:
      print 'You must agree to all licenses to use a BSP.'
    return confirmed

  def _DownloadPackages(self, packages, tmp_dir):
    """Downloads a set of packages to a temporary directory.

    Also checks download packages for being the correct version,
    and confirms licenses if any are found.

    Args:
      packages - A list of package.Package to download.

    Returns:
      A dictionary mapping tmp_dir -> package, where tmp_dir is the
    path to the temporary dir the package was downloaded to.
      None if the download fails.
    """
    package_map = {}

    top_of_tree = util.GetBDKPath()

    for package in packages:
      # Check if the package is already downloaded and up to date.
      package_status = package.Status(top_of_tree)
      if package_status == status.INSTALLED:
        print 'Package "{0}" is already installed and up to date.'.format(
          package.name)
        continue
      elif package_status == status.INCORRECT_VERSION:
        print 'Installed package "{0}" is not at the correct version'.format(
          package.name)
        return None
      elif package_status == status.INVALID:
        print 'Installed package "{0}" is in a broken state.'.format(
          package.name)
        return None

      print 'Downloading package "{0}"...'.format(package.name)

      # Download to the temp directory.
      tmp_subdir = tempfile.mkdtemp(dir=tmp_dir)
      package_status = package.Download(tmp_subdir)
      if (package_status == status.NOT_INSTALLED or
          package_status == status.INVALID):
        print 'Trouble downloading package "{0}".'.format(package.name)
        return None
      elif package_status == status.INCORRECT_VERSION:
        print 'Remote package "{0}" is the incorrect version.'.format(package.name)
        return None

      # Confirm the license, if there is one.
      if not self._CheckLicense(package, tmp_subdir):
        return None

      # Add the newly downloaded directory to the directory mapping
      package_map[tmp_subdir] = package

    return package_map

  def _ExtractPackages(self, package_map):
    """Extracts a set of packages from temporary directories to their destinations.

    Args:
      package_map - A dictionary mapping tmp_dir -> package.

    Returns:
      True if successful.
      False otherwise.
    """
    extracted = []
    top_of_tree = util.GetBDKPath()
    for (tmp_subdir, package) in package_map.iteritems():
      if not package.Extract(tmp_subdir, top_of_tree):
        # BSP install is all or nothing; if one extraction fails
        # undo all that succeeded.
        for extracted_package in extracted:
          extracted_package.Uninstall(top_of_tree)
        return False
      else:
        extracted.append(package)

    return True


  def Download(self, device, tmp_base=None):
    """Downloads all packages for a device BSP.

    Args:
      device - the short name of the device to download the BSP for.
      tmp_base - (optional) the directory to temporarily download to while
        checking packages. Defaults to BDK config dir.

    Returns:
      True if successful,
      False otherwise.
    """

    manifest = manifest_reader.Read()

    if device not in manifest:
      print 'Unrecognized device name:', device
      return False

    print 'Installing {0} BSP.'.format(device)

    packages = manifest[device]['packages']

    # Two phase download, so downloading can appear atomic
    # and doesn't mess up the actual tree if it fails.
    result = False
    tmp_dir = tempfile.mkdtemp(dir=(tmp_base or util.GetBrunchConfigDir()))
    try:
      package_map = self._DownloadPackages(packages, tmp_dir)
      if package_map is not None:
        result = self._ExtractPackages(package_map)
    finally:
      shutil.rmtree(tmp_dir)

    if result:
      print 'Successfully installed {0} BSP.'.format(device)
    else:
      print 'Failed to install {0} BSP.'.format(device)

    return result
