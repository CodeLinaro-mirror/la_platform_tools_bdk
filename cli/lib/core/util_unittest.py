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


"""Tests for util.py"""


import unittest

from core import util
from test import stubs


class UtilTest(unittest.TestCase):
  """Tests for the Util functions."""

  def setUp(self):
    self.stub_os = stubs.StubOs()
    self.stub_open = stubs.StubOpen(self.stub_os)

    util.os = self.stub_os
    util.open = self.stub_open.open

  def test_bdk_config_dir(self):
    # Global, so we have to clear it for testing.
    # pylint: disable=protected-access
    util._BDK_BASE = None
    self.stub_os.environ = {'HOME': 'my/home/dir'}
    self.stub_os.should_makedirs = ['my/home/dir/.brillo']
    self.assertEqual(util.GetBdkConfigDir(), 'my/home/dir/.brillo')
    self.assertTrue(self.stub_os.path.isdir('my/home/dir/.brillo'))

  def test_bdk_config_dir_environment_set(self):
    # Global, so we have to clear it for testing.
    # pylint: disable=protected-access
    util._BDK_BASE = None
    self.stub_os.environ = {'HOME': 'my/home/dir',
                            'BRILLO_CONFIG_DIR': 'not/home'}
    self.stub_os.path.should_be_dir = ['not/home']
    self.assertEqual(util.GetBdkConfigDir(), 'not/home')
    self.assertTrue(self.stub_os.path.isdir('not/home'))

  def test_bdk_config_dir_invalid_env(self):
    # Global, so we have to clear it for testing.
    # pylint: disable=protected-access
    util._BDK_BASE = None
    self.stub_os.environ = {'HOME': 'my/home/dir',
                            'BRILLO_CONFIG_DIR': 'not/home'}
    with self.assertRaisesRegexp(util.PathError, 'not/home'):
      util.GetBdkConfigDir()

  def test_bdk_path(self):
    # We use startswith since it might also be .pyc if unit tests have been
    # previously run.
    self.assertTrue(__file__.startswith(
        util.GetBDKPath('cli', 'lib', 'core', 'util_unittest.py')))

  def test_bdk_version(self):
    self.stub_open.files[util.GetBDKPath('VERSION')] = stubs.StubFile('123.45')
    self.stub_os.path.should_exist = [util.GetBDKPath('VERSION')]
    self.assertEqual(util.GetBDKVersion(), '123.45')

  def test_os_version(self):
    self.stub_open.files[util.GetBDKPath('VERSION')] = stubs.StubFile('67.89')
    self.stub_os.path.should_exist = [util.GetBDKPath('VERSION')]
    self.assertEqual(util.GetOSVersion(), '67.89')

  def test_os_path(self):
    self.stub_open.files[util.GetBDKPath('VERSION')] = stubs.StubFile('01.23')
    self.stub_os.path.should_exist = [util.GetBDKPath('VERSION')]
    # We use startswith since it might also be .pyc if unit tests have been
    # previously run.
    self.assertTrue(__file__.startswith(
        util.GetOSPath('01.23', 'tools', 'bdk', 'cli', 'lib', 'core',
                       'util_unittest.py')))
    # Error should complain about requested version.
    with self.assertRaisesRegexp(util.OSVersionError, '4.5'):
      util.GetOSPath('4.5')

  def test_deprecated_default_os_path(self):
    self.stub_open.files[util.GetBDKPath('VERSION')] = stubs.StubFile('01.23')
    self.stub_os.path.should_exist = [util.GetBDKPath('VERSION')]
    # We use startswith since it might also be .pyc if unit tests have been
    # previously run.
    self.assertTrue(__file__.startswith(
        util.DEPRECATED_GetDefaultOSPath('tools', 'bdk', 'cli', 'lib', 'core',
                                         'util_unittest.py')))

  def test_get_product_dir(self):
    self.stub_os.cwd = '/long/way/down/to/the/bottom/turtle/'
    self.stub_os.path.should_exist = [
        self.stub_os.path.join('/long', util.ANDROID_PRODUCTS_MK),
        self.stub_os.path.join('/long/way/down/to/top',
                               util.ANDROID_PRODUCTS_MK),
        self.stub_os.path.join('/long/way', util.ANDROID_PRODUCTS_MK)]
    # Make sure we find the closest in our direct path.
    self.assertEqual(util.GetProductDir(), '/long/way')

  def test_get_no_product_dir(self):
    self.stub_os.cwd = '/long/way/down/to/the/bottom/turtle/'
    self.stub_os.path.should_exist = [
        self.stub_os.path.join('/other', util.ANDROID_PRODUCTS_MK)]
    self.assertEqual(util.GetProductDir(), None)

  def test_get_project_spec(self):
    self.stub_os.cwd = '/long/way/down/to/the/bottom/turtle/'
    self.stub_os.path.should_exist = [
        self.stub_os.path.join('/long', util.PROJECT_SPEC_FILENAME),
        self.stub_os.path.join('/long/way/down/to/top',
                               util.PROJECT_SPEC_FILENAME),
        self.stub_os.path.join('/long/way', util.PROJECT_SPEC_FILENAME)]
    # Make sure we find the closest in our direct path.
    self.assertEqual(util.FindProjectSpec(),
                     self.stub_os.path.join('/long/way',
                                            util.PROJECT_SPEC_FILENAME))

  def test_get_no_project_spec(self):
    self.stub_os.cwd = '/long/way/down/to/the/bottom/turtle/'
    self.stub_os.path.should_exist = [
        self.stub_os.path.join('/other', util.PROJECT_SPEC_FILENAME)]
    self.assertEqual(util.FindProjectSpec(), None)

  def test_android_product_out(self):
    self.assertEqual(util.GetAndroidProductOut('platform/dir/', 'board_name'),
                     'platform/dir/target/product/board_name')

  def test_get_host(self):
    self.stub_os.SetUname(('Linux', 'host_name.website.com', '99.99-awesome',
                           'stuff', 'x86_64'))
    self.assertEqual(util.GetHostArch(), 'linux-x86')

  def test_get_bad_host(self):
    self.stub_os.SetUname(('OSX', 'host_name.website.com', '99.99-awesome',
                           'stuff', 'x86_64'))
    with self.assertRaises(util.HostUnsupportedArchError):
      util.GetHostArch()
