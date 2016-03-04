#
# Copyright (C) 2016 The Android Open Source Project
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


"""Functions for building code."""


import os
import subprocess

from bsp import manifest
from bsp import status
from commands.bsp import DEFAULT_MANIFEST_FILE
from core import tool
from core import util


class Error(Exception):
  """General build failure."""

class VersionError(Error):
  """Raised when an invalid Brillo OS version is requested."""

class BspError(Error):
  """Raised when the requested BSP is not installed."""

class BuildTypeError(Error):
  """Raised when an invalid build type is given."""


BUILD_TYPES = ('user', 'userdebug', 'eng')


def _GetBuildScript(brillo_source_dir, bsp, build_type, out_dir=None,
                    extra_make_args=None):
  """Creates a shell script to run a platform build.

  The script is small but uses several variables, which is why it's
  easier just to build it here and run it directly. If the script
  expands to be more complicated we probably want to move it into its
  own file.

  Args:
    brillo_source_dir: path to Brillo source tree
    bsp: name of the BSP to build.
    build_type: one of BUILD_TYPES.
    out_dir: directory for build output or None to build in-tree.
    extra_make_args: additional make args as a list of strings or None.

  Returns:
    A string shell script that will build the platform.
  """
  make_args = []

  if out_dir is not None:
    # Android build treats relative paths as relative to the source root, use
    # abspath() to put it relative to the caller's current directory instead.
    make_args.append('OUT_DIR="{}"'.format(os.path.abspath(out_dir)))

  if extra_make_args:
    make_args.extend(extra_make_args)

  cmds = ['cd "{}"'.format(brillo_source_dir),
          '. build/envsetup.sh',
          'lunch "{}-{}"'.format(bsp, build_type),
          'm {}'.format(' '.join(make_args))]

  # Link all commands with && to exit immediately if one fails.
  return ' && '.join(cmds)


def _GetBrilloSourceDir(brillo_os_version):
  """Returns a path to the root of the source tree.

  Args:
    brillo_os_version: the Brillo OS version to find.

  Returns:
    A path to the root of the source tree.

  Raises:
    VersionError: couldn't find the required version.
  """
  # For now we only support building with the current BDK version.
  # TODO(http://b/27441238): allow targeting any downloaded Brillo OS.
  if brillo_os_version != util.GetBDKVersion():
    raise VersionError(
        'Requested Brillo OS version {} does not match BDK version {}'.format(
            brillo_os_version, util.GetBDKVersion()))
  return util.GetBDKPath()


def _VerifyBspIsAvailable(bsp, brillo_source_dir):
  """Checks that the requested BSP is available for building.

  Args:
    bsp: BSP name.
    brillo_source_dir: path to Brillo source tree containing the BSP
        source and the manifest file.

  Raises:
    BspError: the given BSP is not properly installed.
  """
  # For now use the current BDK's manifest.
  # TODO(http://b/27438281): use the new central manifest to determine OS/BSP
  # compatibility.
  bsp_manifest = manifest.Manifest.FromJson(
      DEFAULT_MANIFEST_FILE, brillo_source_dir)

  if bsp not in bsp_manifest.devices:
    raise BspError('{} is not a known BSP name'.format(bsp))

  # For now allow either INSTALLED or UNRECOGNIZED so that we can test building
  # with a full AOSP checkout.
  # TODO(http://b/27438281): we may need to install the necessary symlinks
  # for this OS/BSP combination here, which would eliminate the need for
  # UNRECOGNIZED.
  bsp_status = bsp_manifest.devices[bsp].Status()
  if bsp_status[0] not in (status.INSTALLED, status.UNRECOGNIZED):
    raise BspError('"{}" BSP error: {}'.format(bsp, bsp_status[1]))


def BuildPlatform(bsp, build_type, brillo_os_version, out_dir=None,
                  extra_make_args=None):
  """Builds the Brillo platform.

  Args:
    bsp: BSP name to build the platform for.
    build_type: one of BUILD_TYPES.
    brillo_os_version: Brillo version to build.
    out_dir: directory for build output or None to build in-tree.
    extra_make_args: additional make args as a list of strings or None.

  Returns:
    The build exit code.

  Raises:
    BspError: |bsp| is not installed.
    BuildTypeError: |build_type| is invalid.
    VersionError: |brillo_os_version| is not installed.
  """
  if build_type not in BUILD_TYPES:
    raise BuildTypeError('Invalid build type: {} (must be one of {})'.format(
        build_type, BUILD_TYPES))

  brillo_source_dir = _GetBrilloSourceDir(brillo_os_version)

  _VerifyBspIsAvailable(bsp, brillo_source_dir)

  build_script = _GetBuildScript(brillo_source_dir, bsp, build_type, out_dir,
                                 extra_make_args)

  # Set up the build environment. We strip out most environment variables,
  # but some values (e.g. USER, TERM) are useful or necessary for the build.
  build_env = {var: os.environ[var] for var in
               tool.ToolWrapper.DEFAULT_PASSTHROUGH_ENV if var in os.environ}

  # The build script uses shell features like && to link multiple commands so
  # we need shell=True.
  # TODO(http://b/27441856): log build output to a file.
  return subprocess.call(build_script, shell=True, env=build_env)
