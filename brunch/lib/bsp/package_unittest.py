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

"""Unittests for classes in package.py"""

import unittest

from test import stubs
import package
import status

class PackageTest(unittest.TestCase):
  def setUp(self):
    self.stub_os = stubs.StubFactory.new(stubs.StubOs)
    self.stub_open = stubs.StubFactory.new(stubs.StubOpen)
    self.stub_open.os = self.stub_os
    self.stub_hashlib = stubs.StubFactory.new(stubs.StubHashlib)
    self.stub_shutil = stubs.StubFactory.new(stubs.StubShutil)
    self.stub_shutil.os = self.stub_os
    self.stub_stdout = stubs.StubStdout()

    package.os = self.stub_os
    package.open = self.stub_open.open
    package.shutil = self.stub_shutil
    package.hashlib = self.stub_hashlib
    package.sys.stdout = self.stub_stdout

    self.stub_popener = stubs.StubPopener(self.stub_os, self.stub_open)
    self.pkg = package.Package('git', 'name', 'path', 'subdir',
                               'remote', 'branch:hash', ['license1', 'license2'],
                               self.stub_popener)

    package.hashlib.should_return = self.pkg.version

  def test_download_git(self):
    download_dir = 'tmp_dir'
    self.stub_os.path.should_exist.append(download_dir)
    # Note: we don't test that tmp_dir/.git exists, because that's
    # hard to write cleanly; so we assume it is created and exists
    # as expected by clone/rev-parse.
    self.stub_popener.AddCommand(['git', 'clone'], pos_out=[-1])
    self.stub_popener.AddCommand(['git', 'rev-parse'], ret_out='hash')
    result = self.pkg.Download(download_dir)
    self.assertEqual(result, status.INSTALLED)

  def test_git_failed_download(self):
    download_dir = 'tmp_dir'
    self.stub_os.path.should_exist.append(download_dir)
    # Note: we don't test that tmp_dir/.git exists, because that's
    # hard to write cleanly; so we assume it is created and exists
    # as expected by clone/rev-parse.
    self.stub_popener.AddCommand(['git', 'clone'], pos_out=[-1], ret_code=-1)
    self.stub_popener.AddCommand(['git', 'rev-parse'], ret_out='hash')
    result = self.pkg.Download(download_dir)
    self.assertEqual(result, status.NOT_INSTALLED)

  def test_git_wrong_version(self):
    download_dir = 'tmp_dir'
    self.stub_os.path.should_exist.append(download_dir)
    # Note: we don't test that tmp_dir/.git exists, because that's
    # hard to write cleanly; so we assume it is created and exists
    # as expected by clone/rev-parse.
    self.stub_popener.AddCommand(['git', 'clone'], pos_out=[-1])
    self.stub_popener.AddCommand(['git', 'rev-parse'], ret_out='wronghash')
    result = self.pkg.Download(download_dir)
    self.assertEqual(result, status.INCORRECT_VERSION)

  def test_download_tar(self):
    self.pkg._type = package.TAR_PACKAGE_TYPE
    download_dir = 'tmp_dir'
    self.stub_os.path.should_exist.append(download_dir)
    self.stub_popener.AddCommand(['curl'], out_args=['-o'])
    # Again, side effects of popen are hard to encode, so this doesn't
    # reflect that the '-C' output directory will get populated by tar.
    self.stub_popener.AddCommand(['tar'], in_args=['-C', '-xzf'])
    result = self.pkg.Download(download_dir)
    self.assertEqual(result, status.INSTALLED)

  def test_tar_failed_download(self):
    self.pkg._type = package.TAR_PACKAGE_TYPE
    download_dir = 'tmp_dir'
    self.stub_os.path.should_exist.append(download_dir)
    self.stub_popener.AddCommand(['curl'], out_args=['-o'], ret_code=-1)
    self.stub_popener.AddCommand(['tar'], in_args=['-C', '-xzf'])
    result = self.pkg.Download(download_dir)
    self.assertEqual(result, status.NOT_INSTALLED)

  def test_tar_wrong_version(self):
    self.pkg._type = package.TAR_PACKAGE_TYPE
    download_dir = 'tmp_dir'
    self.stub_os.path.should_exist.append(download_dir)
    self.stub_popener.AddCommand(['curl'], out_args=['-o'])
    self.stub_popener.AddCommand(['tar'], in_args=['-C', '-xzf'])
    self.stub_hashlib.should_return = 'wrong_version'
    result = self.pkg.Download(download_dir)
    self.assertEqual(result, status.INCORRECT_VERSION)

  def test_check_license(self):
    download_dir = 'tmp_dir'
    out_of_scope_license = 'tmp_dir/license1'
    non_license = 'tmp_dir/subdir/not_license.txt'
    license1 = 'tmp_dir/subdir/license1'
    license2 = 'tmp_dir/subdir/subsubdir/license2'
    wrong_subdir_license = 'tmp_dir/wrong_subdir/license1'
    self.stub_os.path.should_exist += [out_of_scope_license, non_license, license1,
                                       license2, wrong_subdir_license]
    self.stub_open.files[out_of_scope_license] = stubs.StubFile('This is a license for everything')
    self.stub_open.files[non_license] = stubs.StubFile('This is not a license')
    self.stub_open.files[license1] = stubs.StubFile('A license for what we care about')
    self.stub_open.files[license2] = stubs.StubFile('A sublicense for what we care about')
    self.stub_open.files[wrong_subdir_license] = stubs.StubFile('License for incorrect subdir')
    self.pkg.CheckLicenses(download_dir, True)
    # All subdir licenses, including deeper ones, should be read
    self.assertTrue('A license for what we care about' in self.stub_stdout.printed)
    self.assertTrue('A sublicense for what we care about' in self.stub_stdout.printed)
    # Only subdir licenses should be read
    self.assertFalse('a license for everything' in self.stub_stdout.printed)
    self.assertFalse('incorrect subdir' in self.stub_stdout.printed)
    # Only licenses should be read
    self.assertFalse('not a license' in self.stub_stdout.printed)

  def test_status(self):
    self.stub_os.path.should_be_dir = []
    self.assertEqual(self.pkg.Status('install'), status.NOT_INSTALLED)
    files = ['install/path/file1', 'install/path/subdir/file2',
             'install/path/subdir/file3', 'install/path/other_dir/file4']
    self.stub_os.path.should_be_dir += ['install', 'install/path', 'install/path/subdir',
                                        'install/path/other_dir']
    self.stub_os.path.should_exist += files
    self.assertEqual(self.pkg.Status('install'), status.INSTALLED)

  def test_extract(self):
    download_dir = 'tmp_dir'
    out_of_scope_license = 'tmp_dir/license3'
    non_license = 'tmp_dir/subdir/not_license.txt'
    license1 = 'tmp_dir/subdir/license1'
    license2 = 'tmp_dir/subdir/subsubdir/license2'
    other_file = 'tmp_dir/wrong_subdir/file.cc'
    self.stub_os.path.should_exist += [out_of_scope_license,
                                       non_license, license1, license2, other_file]
    self.stub_os.path.should_be_dir += ['tmp_dir', 'tmp_dir/subdir', 'tmp_dir/wrong_subdir']
    install_dir = 'install'
    # Should not be "installed" prior to extracting
    self.assertEquals(self.pkg.Status(install_dir), status.NOT_INSTALLED)
    self.pkg.Extract(download_dir, install_dir)
    # Should be considered "installed" after extracting
    self.assertEquals(self.pkg.Status(install_dir), status.INSTALLED)
    # Should copy from specified subdir only
    self.assertFalse(self.stub_os.path.exists('install/path/license3'))
    self.assertFalse(self.stub_os.path.exists('install/path/file.cc'))
    self.assertFalse(self.stub_os.path.exists('install/path/wrong_subdir/file.cc'))
    # Should copy everything from specified subdir
    self.assertTrue(self.stub_os.path.exists('install/path/not_license.txt'))
    self.assertTrue(self.stub_os.path.exists('install/path/license1'))
    self.assertTrue(self.stub_os.path.exists('install/path/subsubdir/license2'))
    # Should not remove originals
    self.assertTrue(self.stub_os.path.exists(out_of_scope_license))
    self.assertTrue(self.stub_os.path.exists(non_license))
    self.assertTrue(self.stub_os.path.exists(license1))
    self.assertTrue(self.stub_os.path.exists(license2))
    self.assertTrue(self.stub_os.path.exists(other_file))

  def test_uninstall(self):
    files = ['install/path/file1', 'install/path/subdir/file2',
             'install/path/subdir/file3', 'install/path/other_dir/file4']
    self.stub_os.path.should_be_dir += ['install', 'install/path', 'install/path/subdir',
                                        'install/path/other_dir']
    self.stub_os.path.should_exist += files
    # Prior to uninstall, check that we're installed.
    self.assertEqual(self.pkg.Status('install'), status.INSTALLED)
    self.pkg.Uninstall('install')
    # After uninstall, we should no longer be installed.
    self.assertEqual(self.pkg.Status('install'), status.NOT_INSTALLED)
    # This is basically what status checks, but let's make sure
    # the dirs/files are gone
    self.assertFalse(self.stub_os.path.isdir('install/path'))
    for f in files:
      self.assertFalse(self.stub_os.path.exists(f))
