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
"""Functions and globals to check and report the status of BSPs."""

import os

from tools import bdk_root
from tools import popen

INSTALLED = "Installed"
NOT_INSTALLED = "Not Installed"
INVALID = "Invalid State"

def CheckPackageStatus(directory, branch, expected_hash,
                       popener=popen.Popener()):
  """Check the status of a single package.

  Args:
    directory - path to the directory containing the package.
    branch - repository branch of the package to check.
    expected_hash - expected hash of the given branch.

  Returns:
    NOT_INSTALLED if the directory doesn't exist.
    INSTALLED if the package is in the directory at the correct revision.
    INVALID otherwise.
  """
  if not os.path.isdir(directory):
    return NOT_INSTALLED

  git_dir = os.path.join(directory, ".git")
  hash_check_process = popener.PopenPiped(["git",
                                           "--git-dir=" + git_dir,
                                           "rev-parse",
                                           branch])
  (out, err) = hash_check_process.communicate()
  if hash_check_process.returncode:
    return INVALID
  elif not out.startswith(expected_hash):
    # TODO(arihc): separate status for this (wrong revision).
    #   (only really necessary once we have logic for updating -
    #    currently one must delete the offending directories by hand
    #    and re-install)
    return INVALID
  else:
    return INSTALLED

def CheckDeviceStatus(device_manifest):
  """Checks the status of a device.

  Args:
    device_manifest - The manifest dictionary of the device.

  Returns:
    INVALID if any packages are invalid.
    NOT_INSTALLED if no packages are invalid, but one or more are missing.
    INSTALLED if all packages are installed.
  """
  top_of_tree = bdk_root.BDKRoot()

  status = INSTALLED
  for package in device_manifest["packages"]:
    expected_location = os.path.join(top_of_tree, package["path"])
    package_status = CheckPackageStatus(expected_location, package["branch"],
                                        package["hash"])
    if (package_status == INVALID or
        (status != INVALID and package_status == NOT_INSTALLED)):
      status = package_status

  return status
