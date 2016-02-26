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

"""Tests for bdk_config.py"""

import StringIO
import unittest

from core.parsing import bdk_config
from core.parsing import dependency
from core.parsing import packs


MINIMAL_BOARD_XML = '''
<!-- Boards use the same OS version namespace. -->
<packs namespace="brillo.1">
  <pack name="edison_core">
    <provides pack="board.core"/>
  </pack>
</packs>
'''


MINIMAL_OS_XML = '''
<packs namespace="brillo.1">
  <pack name="all_of_brillo">
    <provides pack="os.core"/>
    <requires pack="board.core"/>
  </pack>
</packs>
'''


MINIMAL_BDK_XML = '''
<bdk-config>
  <packs namespace="sample">
    <pack name="ledflasher">
      <requires pack="os.core"/>
      <copy recurse="true" from="service/ledflasher/bin/*" to="/system/bin/"/>
    </pack>
  </packs>
  <targets>
    <target pack="sample.ledflasher" os="brillo.1" board="edison"/>
  </targets>
</bdk-config>
'''


class BdkConfigTest(unittest.TestCase):
  def setUp(self):
    os = StringIO.StringIO(MINIMAL_OS_XML)
    board = StringIO.StringIO(MINIMAL_BOARD_XML)
    self.minimal_board = packs.PacksFactory().new(file=board)
    self.minimal_os = packs.PacksFactory().new(file=os)

  def tearDown(self):
    pass


class TestParse(BdkConfigTest):
  def test_minimal_ok(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML)
    b = bdk_config.BdkConfig()
    b.from_file([self.minimal_os, self.minimal_board], s)

  def test_minimal_no_os(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML)
    b = bdk_config.BdkConfig()
    # There will be no global suppliers of "os.core".
    with self.assertRaises(dependency.UndefinedPackError):
      b.from_file([], s)

  def test_minimal_wrong_os_version(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML)
    b = bdk_config.BdkConfig()
    # Create a mismatched os pack version.
    self.minimal_os.namespace = 'brillo.2'
    self.minimal_board.namespace = 'brillo.2'
    with self.assertRaises(dependency.UnsatisfiedVirtualPackError):
      b.from_file([self.minimal_os, self.minimal_board], s)

  def test_minimal_wrong_board_version(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML)
    b = bdk_config.BdkConfig()
    # Create a mismatched os pack version.
    self.minimal_board.namespace = 'brillo.2'
    with self.assertRaises(dependency.UnsatisfiedVirtualPackError):
      b.from_file([self.minimal_os, self.minimal_board], s)

  def test_minimal_requires_missing_pack(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML.replace('os.core', 'missing.pack'))
    b = bdk_config.BdkConfig()
    # Create a mismatched os pack version.
    with self.assertRaises(dependency.UndefinedPackError):
      b.from_file([self.minimal_os, self.minimal_board], s)

  def test_minimal_requires_overpopulated_os_virtual(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML)
    b = bdk_config.BdkConfig()
    # Add an extra pack that provides os.core so that the
    # autoselection for os prefix fails.
    os = StringIO.StringIO(MINIMAL_OS_XML.replace(
      'all_of_brillo', 'the_other_half'))
    os_dupe = packs.PacksFactory().new(file=os)
    with self.assertRaises(dependency.UnsatisfiedVirtualPackError):
      b.from_file([os_dupe, self.minimal_os, self.minimal_board], s)

  def test_minimal_requires_unfulfilled_virtual(self):
    s = StringIO.StringIO(MINIMAL_BDK_XML.replace('os.core', 'some.pack'))
    b = bdk_config.BdkConfig()
    # Create a single implementation for the virtual, but since it will
    # not be autoselected by the os-prefix, an error will be raised that
    # suggests this new pack: project_extras.all_of_brillo.
    os = StringIO.StringIO(MINIMAL_OS_XML.\
      replace('brillo.1', 'project_extras').\
      replace('os.core', 'some.pack'))
    os_dupe = packs.PacksFactory().new(file=os)
    with self.assertRaises(dependency.UnsatisfiedVirtualPackError):
      b.from_file([os_dupe, self.minimal_os, self.minimal_board], s)

  def test_bdk_complex_no_os(self):
    p = '../../schema/testcases/pass/bdk_complex.xml'
    b = bdk_config.BdkConfig()
    with self.assertRaises(dependency.UndefinedPackError) as upe:
      b.from_file([], p)
    for line in str(upe.exception).split('\n'):
      # Expect only undefined os packs.
      self.assertIn('Undefined pack "os.', line)

  def test_bdk_complex_wrong_os(self):
    bdk_path = '../../schema/testcases/pass/bdk_complex.xml'
    b = bdk_config.BdkConfig()
    os_paths = ['../../schema/testcases/pass/brillo.12.xml',
                '../../schema/testcases/pass/brillo.12.common.xml']
    os = []
    for p in os_paths:
      os.append(packs.PacksFactory().new(path=p))
    with self.assertRaises(dependency.UnsatisfiedVirtualPackError) as uvpe:
      b.from_file(os, bdk_path)
    for line in str(uvpe.exception).split('\n'):
      # Expect candidates from brillo.12 because the first target is brillo.8
      # and will be unable to satisfy virtuals from the os.
      self.assertIn('may satisfy the requirement: [\'brillo.12.', line)

  def test_bdk_complex_fulfilled(self):
    bdk_path = '../../schema/testcases/pass/bdk_complex.xml'
    b = bdk_config.BdkConfig()
    os_paths = ['../../schema/testcases/pass/brillo.12.xml',
                '../../schema/testcases/pass/brillo.12.common.xml',
                '../../schema/testcases/pass/brillo.8.xml',
                '../../schema/testcases/pass/brillo.8.common.xml']
    os = []
    for p in os_paths:
      os.append(packs.PacksFactory().new(path=p))
    b.from_file(os, bdk_path)
    expected_target_names = ['doorman_ed', 'doorman_db', 'doorman_ab',
                             'doorman_2_db', 'doorman_2_ed', 'doorman_2_ab',
                             'doorman_2_cba']
    self.assertEqual(expected_target_names, b.targets.keys())
    expected_doorman_2_cba_packs = ['speech.synth_service',
      '3p.opencv.libopencv', 'products.doorman', 'soc.hw.vision.libface_offload',
      'brillo.12.audiorec', 'products.doorman_v2', '3p.cloud.voice_api',
      'products.doorman_v2_hw', 'speech.local_synth', 'brillo.12.core_stuff',
      'cam.facerecr_v2', 'mic.cloud_voicerec', 'mic.local_voicerec',
      'brillo.12.new_super_cam', '3p.sndobj.libsndobj', 'brillo.12.peripheral_iod']
    self.assertEqual(expected_doorman_2_cba_packs,
                     b.targets['doorman_2_cba'].packmap.map.keys())
    expected_files = ['/system/bin/cloud_voiced', '/lib/libfacerecr-2.0.so',
      '/system/etc/init.d/local_voiced.init', '/lib/facerecrd',
      '/system/etc/init.d/cloud_voiced.init',
      '/system/bin/', '/system/lib/libsndobj-1.2.so', '/data/voice_api.wsdl',
      '/system/lib/libcloudvoice.so', '/data/speech/training/',
      '/system/bin/local_voiced', '/system/lib/libspeech-be.so',
      '/system/etc/init.d/facerecerd.init', '/system/lib/libface_offload.so']
    self.assertEqual(expected_files,
      b.targets['doorman_2_cba'].packmap.copy_destinations.keys())
