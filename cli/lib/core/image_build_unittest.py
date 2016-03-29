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
from core import selinux_stub
from core import util_stub
from environment import sysroot_stub
from project import dependency
from project import pack
from project import packmap_stub
from project import project_spec_stub
from project import target_stub
from test import stubs


class TestBase(unittest.TestCase):
  _BSP = 'test_board'
  _BSP_VERSION = '0.1'
  _BUILD_TYPE = 'user'
  _BRILLO_VERSION = '9.9'
  _COPY_DIR = '/product/artifacts'
  _PLATFORM_DIR = '/foo/bar'
  _IMAGE_OUT_DIR = '/baz/pop'


class BuildImageTest(TestBase):
  def setUp(self):
    self.stub_os = stubs.StubOs()

    self.stub_fileinput = stubs.StubFileinput()
    self.stub_selinux = selinux_stub.StubSelinux()
    self.stub_subprocess = stubs.StubSubprocess()
    self.stub_sysroot_generator = sysroot_stub.StubSysrootGenerator()
    self.stub_tempfile = stubs.StubTempfile(self.stub_os)
    self.stub_util = util_stub.StubUtil(os_version=self._BRILLO_VERSION)

    image_build.fileinput = self.stub_fileinput
    image_build.os = self.stub_os
    image_build.selinux = self.stub_selinux
    image_build.subprocess = self.stub_subprocess
    image_build.sysroot = self.stub_sysroot_generator
    image_build.tempfile = self.stub_tempfile
    image_build.util = self.stub_util

    self.target = target_stub.StubTarget(
      board=self._BSP, os_version=self._BRILLO_VERSION)

  def SetupForImageImage_Build(self, image_type):
    """Helper: establishes pre-reqs for successful image image_build.

    Returns the expected subprocess call.
    """
    # Must be linux
    self.stub_os.SetUname(('linux', '', '', '', ''))

    # Must have copy dir, product out dir, image out dir,
    # host tools, and image_build tools.
    product_out_dir = self.stub_util.GetAndroidProductOut(self._PLATFORM_DIR,
                                                          self._BSP)
    self.product_out_dir = product_out_dir
    self.stub_os.path.should_be_dir = [
      self._COPY_DIR, product_out_dir, self._IMAGE_OUT_DIR,
      self.stub_os.path.join(self._PLATFORM_DIR, 'host',
                             self.stub_util.GetHostArch(), 'bin'),
      self.stub_util.GetOSPath(self._BRILLO_VERSION,
                               'build', 'tools', 'releasetools')]

    # Willing to make an image_build root in a temp dir.
    self.stub_os.should_makedirs = [self.stub_tempfile.temp_dir]
    # Image_Build root should copy the copy_dir to image_type
    self.stub_sysroot_generator.should_add_dir = [
      (self._COPY_DIR, image_type, True)]
    # Image_Build root should get system_image_info.txt, and modify it.
    self.stub_fileinput.should_touch = [self.stub_os.path.join(
      self.stub_tempfile.temp_dir, 'image_info.txt')]

    expected_call = [
      'build_image.py',
      self.stub_os.path.join(self.stub_tempfile.temp_dir, image_type),
      self.stub_os.path.join(self.stub_tempfile.temp_dir, 'image_info.txt'),
      self.stub_os.path.join(self._IMAGE_OUT_DIR, '{}.img'.format(image_type)),
      product_out_dir]

    return expected_call


class BuildOdmImageTest(BuildImageTest):
  def SetupForImageImage_Build(self):
    """Helper: establishes pre-reqs for successful image image_build.

    Returns the expected subprocess call.
    """
    call = super(BuildOdmImageTest, self).SetupForImageImage_Build('odm')
    self.stub_sysroot_generator.should_write += ['image_info.txt']
    return call

  def test_image_success(self):
    expected_call = self.SetupForImageImage_Build()
    command = self.stub_subprocess.AddCommand()
    self.assertEqual(0, image_build.BuildOdmImage(
      self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))

    command.AssertCallWas(expected_call)

  def test_image_return_exit_code(self):
    """Tests that the make exit code is returned."""
    self.stub_subprocess.AddCommand(ret_code=1)
    self.SetupForImageImage_Build()
    self.assertEqual(1, image_build.BuildOdmImage(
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
          image_build.BuildOdmImage(
            self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR)
      else:
        self.stub_os.should_makedirs.append(self._IMAGE_OUT_DIR)
        self.assertEqual(0, image_build.BuildOdmImage(
          self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))
      # Put it back in.
      self.stub_os.path.should_be_dir.append(directory)

  def test_image_bad_host(self):
    self.SetupForImageImage_Build()
    self.stub_util.arch_is_supported = False
    self.stub_subprocess.AddCommand()
    with self.assertRaises(self.stub_util.HostUnsupportedArchError):
      image_build.BuildOdmImage(
        self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR)


class BuildSystemImageTest(BuildImageTest):
  def SetupForImageImage_Build(self):
    """Helper: establishes pre-reqs for successful image image_build.

    Returns the expected subprocess call.
    """
    expected_call = super(BuildSystemImageTest, self).SetupForImageImage_Build(
      'system')
    # Make sure the built system is copied to system.
    self.stub_sysroot_generator.should_add_dir += [
      (self.stub_os.path.join(self.product_out_dir, 'system'), 'system', True)
    ]
    # Image_Build root should get system_image_info.txt, and modify it.
    self.stub_sysroot_generator.should_add_file = [
      (self.stub_os.path.join(self.product_out_dir, 'obj', 'PACKAGING',
                              'systemimage_intermediates',
                              'system_image_info.txt'), 'image_info.txt')]
    return expected_call

  def test_image_success(self):
    expected_call = self.SetupForImageImage_Build()
    command = self.stub_subprocess.AddCommand()
    self.assertEqual(0, image_build.BuildSystemImage(
      self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))

    command.AssertCallWas(expected_call)

  def test_image_return_exit_code(self):
    """Tests that the make exit code is returned."""
    self.stub_subprocess.AddCommand(ret_code=1)
    self.SetupForImageImage_Build()
    self.assertEqual(1, image_build.BuildSystemImage(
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
          image_build.BuildSystemImage(
            self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR)
      else:
        self.stub_os.should_makedirs.append(self._IMAGE_OUT_DIR)
        self.assertEqual(0, image_build.BuildSystemImage(
          self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR))
      # Put it back in.
      self.stub_os.path.should_be_dir.append(directory)

  def test_image_bad_host(self):
    self.SetupForImageImage_Build()
    self.stub_util.arch_is_supported = False
    self.stub_subprocess.AddCommand()
    with self.assertRaises(self.stub_util.HostUnsupportedArchError):
      image_build.BuildSystemImage(
        self.target, self._PLATFORM_DIR, self._COPY_DIR, self._IMAGE_OUT_DIR)


class CreateTargetCacheTest(TestBase):
  def setUp(self):
    self.spec = project_spec_stub.StubProjectSpec()
    self.target = None
    self.cache_dir = '/base/path'

    p = pack.Pack('my_project', 'main')
    self.copy = pack.Copy(p)
    self.copy.src = '/some/source.txt'
    self.copy.src_type = pack.CopyType.FILE

    self.stub_sysroot_generator = sysroot_stub.StubSysrootGenerator()
    self.stub_os = stubs.StubOs()
    self.stub_glob = stubs.StubGlob(self.stub_os)

    image_build.glob = self.stub_glob
    image_build.os = self.stub_os
    image_build.sysroot = self.stub_sysroot_generator

  def tearDown(self):
    # Make sure all files are copied.
    self.assertEqual(self.stub_sysroot_generator.should_add_file, [])
    self.assertEqual(self.stub_sysroot_generator.should_add_dir, [])
    self.assertEqual(self.stub_sysroot_generator.should_add_glob, [])

  def test_dependency_error(self):
    target = target_stub.StubTarget(board=self._BSP,
      submap_raises=dependency.Error('dep error'))
    with self.assertRaises(dependency.Error):
      image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_skip_os(self):
    p = pack.Pack('brillo.{}'.format(self._BRILLO_VERSION), 'some_os_stuff')
    simple_map = packmap_stub.StubPackMap(
      destinations={'/foo/bar.txt': [pack.Copy(p)]})
    target = target_stub.StubTarget(os='brillo',
      os_version=self._BRILLO_VERSION, board=self._BSP, submaps=[simple_map])
    # sysroot stub will not be touched.
    image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_skip_nonmountpoint(self):
    self.copy.dst = '/system/bin/xyzzy.txt'
    self.copy.dst_type = pack.CopyType.FILE
    odm_copy = pack.Copy(self.copy.pack)
    odm_copy.dst = '/odm/bin/xyzzy.txt'
    odm_copy.dst_type = pack.CopyType.FILE
    odm_copy.src = self.copy.src
    odm_copy.src_type = self.copy.src_type
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy], odm_copy.dst: [odm_copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(odm_copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_file = [(odm_copy.src,
      'odm/bin/xyzzy.txt')]
    image_build.CreateTargetCache(self.spec, target, self.cache_dir,
                                  mountpoint='/odm')

  def test_copy_file_src_file_dst(self):
    self.copy.dst = '/system/bin/xyzzy.txt'
    self.copy.dst_type = pack.CopyType.FILE
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_file = [(self.copy.src,
      'system/bin/xyzzy.txt')]
    image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_copy_glob(self):
    self.copy.src = '/my/bins/*'
    self.copy.src_type = pack.CopyType.GLOB
    self.copy.recurse = False
    self.copy.dst = '/system/bin/'
    self.copy.dst_type = pack.CopyType.DIR
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_glob = [
      (self.copy.src, 'system/bin/', False)]
    image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_copy_glob_recursive(self):
    self.copy.src = '/my/bins/*'
    self.copy.src_type = pack.CopyType.GLOB
    self.copy.recurse = True
    self.copy.dst = '/system/bin/'
    self.copy.dst_type = pack.CopyType.DIR
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_glob = [
      (self.copy.src, 'system/bin/', True)]
    image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_copy_dir(self):
    self.copy.src = '/my/etc/'
    self.copy.src_type = pack.CopyType.DIR
    self.copy.recurse = False
    self.copy.dst = '/system/etc/'
    self.copy.dst_type = pack.CopyType.DIR
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_dir = [
      (self.copy.src, 'system/etc/', False)]
    image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_copy_dir_recurse(self):
    self.copy.src = '/my/etc/'
    self.copy.src_type = pack.CopyType.DIR
    self.copy.recurse = True
    self.copy.dst = '/system/etc/'
    self.copy.dst_type = pack.CopyType.DIR
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_dir = [
      (self.copy.src, 'system/etc/', True)]
    image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_copy_invalid_combos(self):
    combos = [
      (pack.CopyType.DIR, pack.CopyType.FILE, False),
      (pack.CopyType.DIR, pack.CopyType.FILE, True),
      (pack.CopyType.FILE, pack.CopyType.GLOB, False),
      (pack.CopyType.FILE, pack.CopyType.GLOB, True),
      (pack.CopyType.GLOB, pack.CopyType.FILE, False),
      (pack.CopyType.GLOB, pack.CopyType.FILE, True),
    ]
    for tup in combos:
      self.copy.src_type = tup[0]
      self.copy.dst_type = tup[1]
      self.recurse = tup[2]
      self.copy.dst = '/system/bin/xyzzy.txt'
      simple_map = packmap_stub.StubPackMap(
        destinations={self.copy.dst: [self.copy]})
      target = target_stub.StubTarget(submaps=[simple_map])
      with self.assertRaises(image_build.PathError):
        image_build.CreateTargetCache(self.spec, target, self.cache_dir)

  def test_unmanaged_file(self):
    self.copy.dst = '/system/bin/xyzzy.txt'
    self.copy.dst_type = pack.CopyType.FILE
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_file = [(self.copy.src,
      'system/bin/xyzzy.txt')]
    self.stub_os.path.should_exist.append('/base/path/system/foozle/blag')
    image_build.CreateTargetCache(self.spec, target, self.cache_dir, verbose=False)
    self.assertEqual(self.stub_os.path.should_exist, [])

  def test_unmanaged_dir_dir_file(self):
    self.copy.dst = '/system/bin/xyzzy.txt'
    self.copy.dst_type = pack.CopyType.FILE
    simple_map = packmap_stub.StubPackMap(
      destinations={self.copy.dst: [self.copy]})
    target = target_stub.StubTarget(submaps=[simple_map])
    self.stub_sysroot_generator.should_makedirs = [
      self.stub_os.path.dirname(self.copy.dst)[1:]]
    self.stub_sysroot_generator.should_add_file = [(self.copy.src,
      'system/bin/xyzzy.txt')]
    self.stub_os.path.should_exist.append('/base/path/system/foozle/barzle/blag.mal')
    image_build.CreateTargetCache(self.spec, target, self.cache_dir, verbose=False)
    self.assertEqual(self.stub_os.path.should_exist, [])
