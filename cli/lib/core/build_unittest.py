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

"""Unit tests for build.py."""

import os
import unittest

from bsp import device
from bsp import manifest
from bsp import package_stub
from bsp import status
from core import build
from test import stubs

class BuildPlatformTest(unittest.TestCase):
  # Valid arguments listed here so we can test changing one at a time.
  _BSP = 'test_board'
  _BUILD_TYPE = 'user'
  _BRILLO_VERSION = '9.9'
  _OUT_DIR = '/foo/bar'
  _LOG_FILE = os.path.join(_OUT_DIR, 'bdk_last_build.log')

  def setUp(self):
    self.stub_os = stubs.StubOs()
    self.stub_util = stubs.StubUtil(bdk_version=self._BRILLO_VERSION)
    self.stub_subprocess = stubs.StubSubprocess()

    # Allow BuildPlatform() to make the directory for the log file.
    self.stub_os.should_makedirs = [self._OUT_DIR]

    build.os = self.stub_os
    build.util = self.stub_util
    build.subprocess = self.stub_subprocess

    # Create a fake Device with status == INSTALLED and mock out
    # manifest.Manifest.FromJson to return it.
    self.device = device.Device.FromDict(
        {'device_name': self._BSP, 'packages': {'package_1': {}}},
        {'package_1': package_stub.StubPackage('package_1')})
    manifest.Manifest.FromJson = classmethod(
        lambda *args, **kwargs: manifest.Manifest({}, {self._BSP: self.device}))

  def test_success(self):
    make_command = self.stub_subprocess.AddCommand()
    tee_command = self.stub_subprocess.AddCommand()

    self.assertEqual(0, build.BuildPlatform(
        self._BSP, self._BUILD_TYPE, self._BRILLO_VERSION, self._OUT_DIR))

    make_command.AssertCallWas(
        build._GetBuildScript(self.stub_util.bdk_path, self._BSP,
                              self._BUILD_TYPE, self._OUT_DIR),
        stdout=self.stub_subprocess.PIPE, stderr=self.stub_subprocess.STDOUT,
        shell=True, env={})
    tee_command.AssertCallWas(['tee', self._LOG_FILE],
                              stdin=make_command.stdout, env={})

  def test_success_extra_make_args(self):
    """Tests passing additional make args from the user."""
    extra_make_args = ['-j', '40']
    make_command = self.stub_subprocess.AddCommand()
    self.stub_subprocess.AddCommand(['tee', self._LOG_FILE])

    self.assertEqual(0, build.BuildPlatform(
        self._BSP, self._BUILD_TYPE, self._BRILLO_VERSION, self._OUT_DIR,
        extra_make_args=extra_make_args))

    make_command.AssertCallWas(
        build._GetBuildScript(self.stub_util.bdk_path, self._BSP,
                              self._BUILD_TYPE, self._OUT_DIR,
                              extra_make_args=extra_make_args),
        stdout=self.stub_subprocess.PIPE, stderr=self.stub_subprocess.STDOUT,
        shell=True, env={})

  def test_success_env_passthrough(self):
    """Tests passing needed environmental variables through."""
    self.stub_os.environ['USER'] = 'test_user'
    self.stub_os.environ['PATH'] = 'test_path'
    make_command = self.stub_subprocess.AddCommand()
    tee_command = self.stub_subprocess.AddCommand(['tee', self._LOG_FILE])

    self.assertEqual(0, build.BuildPlatform(
        self._BSP, self._BUILD_TYPE, self._BRILLO_VERSION, self._OUT_DIR))

    # Make sure USER passes through but PATH does not.
    make_command.AssertCallContained(env={'USER': 'test_user'})
    tee_command.AssertCallContained(env={'USER': 'test_user'})

  def test_return_exit_code(self):
    """Tests that the make exit code is returned."""
    self.stub_subprocess.AddCommand(ret_code=1)
    self.stub_subprocess.AddCommand(['tee', self._LOG_FILE])

    self.assertEqual(1, build.BuildPlatform(
        self._BSP, self._BUILD_TYPE, self._BRILLO_VERSION, self._OUT_DIR))

  def test_nonexistent_bsp(self):
    """Tests when a BSP is not found at all in the manifest."""
    with self.assertRaises(manifest.BspError):
      build.BuildPlatform(
          'bad_bsp', self._BUILD_TYPE, self._BRILLO_VERSION, self._OUT_DIR)

  def test_invalid_bsp(self):
    """Tests when a BSP is known but not buildable."""
    self.device.Status = lambda: (status.INVALID, '')

    with stubs.StubStdout() as stub_stdout:
      self.assertEqual(
          1,
          build.BuildPlatform(
              self._BSP, self._BUILD_TYPE,
              self._BRILLO_VERSION, self._OUT_DIR))
      # We print a message with the BSP name to stdout.
      self.assertIn(self._BSP, stub_stdout.printed)

  def test_invalid_build_type(self):
    with self.assertRaises(build.BuildTypeError):
      build.BuildPlatform(self._BSP, 'bad_build_type', self._BRILLO_VERSION,
                          self._OUT_DIR)

  def test_invalid_brillo_version(self):
    with self.assertRaises(build.VersionError):
      build.BuildPlatform(self._BSP, self._BUILD_TYPE, 'bad_brillo_version',
                          self._OUT_DIR)
