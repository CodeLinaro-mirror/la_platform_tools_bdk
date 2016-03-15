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


"""Unit tests for image_build.py."""


import copy
import unittest

from core import image_build
from core import util_stub
from environment import sysroot_stub
from project import target_stub
from test import stubs


class BuildImageTest(unittest.TestCase):
  # Valid arguments listed here so we can test changing one at a time.
  _BSP = 'test_board'
  _BSP_VERSION = '0.1'
  _BUILD_TYPE = 'user'
  _BRILLO_VERSION = '9.9'
  _COPY_DIR = '/product/artifacts'
  _PLATFORM_DIR = '/foo/bar'
  _IMAGE_OUT_DIR = '/baz/pop'

  def setUp(self):
    self.stub_os = stubs.StubOs()
    self.stub_util = util_stub.StubUtil(bdk_version=self._BRILLO_VERSION)
    self.stub_subprocess = stubs.StubSubprocess()
    self.stub_tempfile = stubs.StubTempfile(self.stub_os)
    self.stub_fileinput = stubs.StubFileinput()
    self.stub_sysroot_generator = sysroot_stub.StubSysrootGenerator()

    image_build.os = self.stub_os
    image_build.util = self.stub_util
    image_build.subprocess = self.stub_subprocess
    image_build.tempfile = self.stub_tempfile
    image_build.fileinput = self.stub_fileinput
    image_build.sysroot = self.stub_sysroot_generator

    self.target = target_stub.StubTarget(board=self._BSP)

  def SetupForImageImage_Build(self):
    """Helper: establishes pre-reqs for successful image image_build.

    Returns the expected subprocess call.
    """
    # Must be linux
    self.stub_os.SetUname(('linux', '', '', '', ''))

    # Must have copy dir, product out dir, image out dir,
    # host tools, and image_build tools.
    product_out_dir = self.stub_os.path.join(self._PLATFORM_DIR,
                                             'target',
                                             'product',
                                             self._BSP)
    self.stub_os.path.should_be_dir = [
      self._COPY_DIR, product_out_dir, self._IMAGE_OUT_DIR,
      self.stub_os.path.join(self._PLATFORM_DIR, 'host',
                             self.stub_util.GetHostArch(), 'bin'),
      self.stub_util.GetBDKPath('build', 'tools', 'releasetools')]

    # Willing to make an image_build root in a temp dir.
    self.stub_os.should_makedirs = [self.stub_tempfile.temp_dir]
    # Image_Build root should copy in product system and copy dir to 'system'.
    self.stub_sysroot_generator.should_add_dir = [
      (self.stub_os.path.join(product_out_dir, 'system'), 'system', True),
      (self._COPY_DIR, 'system', True)]
    # Image_Build root should get system_image_info.txt, and modify it.
    self.stub_sysroot_generator.should_add_file = [
      (self.stub_os.path.join(product_out_dir, 'obj', 'PACKAGING',
                              'systemimage_intermediates',
                              'system_image_info.txt'), '')]
    self.stub_fileinput.should_touch = [self.stub_os.path.join(
      self.stub_tempfile.temp_dir, 'system_image_info.txt')]

    expected_call = [
      'build_image.py',
      self.stub_os.path.join(self.stub_tempfile.temp_dir, 'system'),
      self.stub_os.path.join(self.stub_tempfile.temp_dir,
                             'system_image_info.txt'),
      self.stub_os.path.join(self._IMAGE_OUT_DIR, 'system.img'),
      product_out_dir]

    return expected_call

  def test_image_success(self):
    expected_call = self.SetupForImageImage_Build()
    command = self.stub_subprocess.AddCommand()
    self.assertEqual(0, image_build.BuildImage(
      self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))

    command.AssertCallWas(expected_call)

  def test_image_return_exit_code(self):
    """Tests that the make exit code is returned."""
    self.stub_subprocess.AddCommand(ret_code=1)
    self.SetupForImageImage_Build()
    self.assertEqual(1, image_build.BuildImage(
      self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))

  def test_image_missing_paths(self):
    self.SetupForImageImage_Build()
    original_dirs = copy.deepcopy(self.stub_os.path.should_be_dir)
    for directory in original_dirs:
      self.stub_subprocess.AddCommand()
      # Take a dir out.
      self.stub_os.path.should_be_dir.remove(directory)
      # Check that we fail on all except the output dir.
      if directory != self._IMAGE_OUT_DIR:
        with self.assertRaises(image_build.PathError):
          image_build.BuildImage(
            self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR)
      else:
        self.stub_os.should_makedirs.append(self._IMAGE_OUT_DIR)
        self.assertEqual(0, image_build.BuildImage(
          self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))
      # Put it back in.
      self.stub_os.path.should_be_dir.append(directory)

  def test_image_bad_host(self):
    self.SetupForImageImage_Build()
    self.stub_util.arch_is_supported = False
    self.stub_subprocess.AddCommand()
    with self.assertRaises(self.stub_util.HostUnsupportedArchError):
      image_build.BuildImage(
        self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR)
