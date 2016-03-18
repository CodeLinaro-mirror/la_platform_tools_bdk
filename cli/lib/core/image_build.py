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


"""Functions for building an image."""


import fileinput
import os
import subprocess
import tempfile

from core import tool
from core import util
from environment import sysroot


class Error(Exception):
  """General build failure."""


class PathError(Error):
  """Raised when a provided path does not meet expectations."""


def _CheckBuildImagePaths(copy_dir, output_dir, product_out, host_tools,
                          build_tools):
  """Checks that all paths necessary for an image build meet expectations.

  Does not validate the contents of any paths.
  Will create an empty output_dir if it doesn't already exist.

  Args:
    copy_dir: A directory of user files to copy into the image. May be None.
    output_dir: Directory where image build output should be placed.
    product_out: Directory where the built platform can be found.
    host_tools: Directory where host tools can be found.
    build_tools: Directory where build tools can be found.

  Raises:
    PathError: An expected directory cannot be found or isn't a dir.
  """
  if copy_dir and not os.path.isdir(copy_dir):
    raise PathError('Copy target "{}" is not a directory.'.format(copy_dir))
  if os.path.isfile(output_dir):
    raise PathError('Can not create output dir "{}", is a file'.format(
      output_dir))
  if not os.path.isdir(product_out):
    raise PathError(
      'Could not find platform build output "{}". '
      'Use `bdk build platform` to build it.'.format(
        product_out))
  if not os.path.isdir(host_tools):
    # Probably tampered with/not built.
    raise PathError(
      'Could not find host tools directory ({}). '
      'Use `bdk build platform` to build it.'.format(host_tools))
  if not os.path.isdir(build_tools):
    # This should only be missing if it was tampered with.
    raise PathError(
      'Could not find build tools directory ({}). '
      'You may need to re-download the OS version.'.format(
        build_tools))

  if not os.path.isdir(output_dir):
    os.makedirs(output_dir)

def BuildImage(target, platform_out, copy_dir, output_dir):
  """Builds the Brillo platform.

  Caller should validate target OS before calling.

  Args:
    target: core.parsing.target.Target to build an image of.
    platform_out: Directory where platform build output can be found.
    copy_dir: Directory to copy user artifacts from.
    output_dir: Directory to place built system.img in.

  Returns:
    The image build exit code.

  Raises:
    PathError: An expected directory cannot be found or isn't a dir.
    util.HostUnsupportedArchError: The host is an unsupported architecture.
  """
  # Set some useful variables.
  build_tools = util.GetBDKPath('build', 'tools', 'releasetools')
  product_out = os.path.join(platform_out, 'target',
                             'product', target.board)
  host_arch = util.GetHostArch()
  host_tools = os.path.join(platform_out, 'host', host_arch, 'bin')
  output_file = os.path.join(output_dir, 'system.img')
  ret = 1

  # Check that all required inputs and tools exist.
  _CheckBuildImagePaths(copy_dir, output_dir, product_out, host_tools,
                        build_tools)

  tmp_dir = tempfile.mkdtemp()
  build_root = sysroot.Sysroot(tmp_dir)
  try:
    # Setup a build root.
    # Combine the platform system and user product in <build_root>/system.
    build_root.AddDir(os.path.join(product_out, 'system'), 'system',
                      symlinks=True)
    # TODO(b/27599372): copy based on target packs, not an additonal arg.
    if copy_dir:
      build_root.AddDir(copy_dir, 'system', symlinks=True)

    # Add and update a copy of system_image_info.txt
    build_root.AddFile(os.path.join(product_out,
                                    'obj',
                                    'PACKAGING',
                                    'systemimage_intermediates',
                                    'system_image_info.txt'))
    for line in fileinput.input(build_root.Path('system_image_info.txt'),
                                inplace=True):
      # We just want to change the selinux file contexts.
      if line.startswith('selinux_fc'):
        # For now, use the file context generated during the build.
        # TODO(b/27409446): use a different generated file_contexts.bin
        #   based on system image spec.
        line = 'selinux_fc=' + os.path.join(product_out,
                                            'root',
                                            'file_contexts.bin')
      print line

    # Build an image from the build root.
    additional_path = host_tools + os.pathsep + build_tools
    if 'PATH' in os.environ:
      os.environ['PATH'] += os.pathsep + additional_path
    else:
      os.environ['PATH'] = additional_path
    ret = subprocess.call(['build_image.py',
                           build_root.Path('system'),
                           os.path.join(tmp_dir, 'system_image_info.txt'),
                           output_file,
                           product_out])
  finally:
    # We've made (or failed to make) our image, dismantle the build root.
    build_root.Destroy()

  return ret
