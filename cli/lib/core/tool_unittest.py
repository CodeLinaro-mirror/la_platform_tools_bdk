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

"""Tests for tool.py"""


import unittest

from core import config
from core import tool
from test import stubs


class ToolWrapperTest(unittest.TestCase):
  def setUp(self):
    self.stub_subprocess = stubs.StubSubprocess()

    tool.util = stubs.StubUtil()
    tool.os = stubs.StubOs()
    tool.subprocess = self.stub_subprocess

    self.saved_props = (config.DictStore.REQUIRED_PROPS,
                        config.DictStore.OPTIONAL_PROPS)
    config.DictStore.REQUIRED_PROPS = config.ProductFileStore.REQUIRED_PROPS
    config.DictStore.OPTIONAL_PROPS = config.ProductFileStore.OPTIONAL_PROPS
    self.store = config.DictStore()
    self.store.device = 'somedevice'

    self.product_path = 'product_path'

  def tearDown(self):
    config.DictStore.REQUIRED_PROPS = self.saved_props[0]
    config.DictStore.OPTIONAL_PROPS = self.saved_props[1]


class TestToolRun(ToolWrapperTest):
  def test_base(self):
    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    t.environment.clear()
    t.environment['PATH'] = 'abc:123'
    t.environment['BAZ'] = 'B "A" R'

    for exit_code in (0, 1):
      command = self.stub_subprocess.AddCommand(ret_code=exit_code)

      self.assertEqual(exit_code, t.run(['arg1']))
      command.AssertCallWas(['/my/tool', 'arg1'], shell=False, cwd=None,
                            env={'PATH': 'abc:123', 'BAZ': 'B "A" R'})

  def test_sigabrt(self):
    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    self.stub_subprocess.AddCommand(['/my/tool', 'arg1'], ret_code=-6)

    self.assertEqual(128 + 6, t.run(['arg1']))

  def test_cwd(self):
    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    t.set_cwd('/here')
    command = self.stub_subprocess.AddCommand(['/my/tool'])

    self.assertEqual(0, t.run(['arg1']))
    command.AssertCallContained(cwd='/here')


class TestToolEnvironment(ToolWrapperTest):

  def test_baseline(self):
    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    t.environment.clear()
    t.environment['PATH'] = 'abc:123'
    t.environment['BAZ'] = 'B "A" R'
    command = self.stub_subprocess.AddCommand()

    self.assertEqual(0, t.run(['arg1']))
    command.AssertCallWas(['/my/tool', 'arg1'], shell=False, cwd=None,
                          env={'PATH': 'abc:123', 'BAZ': 'B "A" R'})

  def test_no_path(self):
    """Ensures no exceptions if there is no PATH."""
    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    command = self.stub_subprocess.AddCommand(['/my/tool', 'arg1'])

    self.assertEqual(0, t.run(['arg1']))
    self.assertEqual('/dev/tools/cli', command.GetCallArgs()[1]['env']['PATH'])

  def test_untouchable(self):
    """Tests config/bdk/allowed_environ limits."""
    self.store.bdk.allowed_environ = 'BDK_PATH'
    tool.os.environ['BDK_PATH'] = '/path/to/crazy/town'

    # Silence stdout; trying to pass BDK_PATH prints a warning.
    with stubs.StubStdout() as stub_stdout:
      t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
      # If we change to stderr this will fail and we can remove this code.
      self.assertNotEqual('', stub_stdout.printed)
    command = self.stub_subprocess.AddCommand(['/my/tool', 'arg1'])

    self.assertEqual(0, t.run(['arg1']))
    self.assertEqual('/some/bdk/path',
                     command.GetCallArgs()[1]['env']['BDK_PATH'])

  def test_passthrough(self):
    """Ensures config/bdk/allowed_environ is respected."""
    self.store.bdk.allowed_environ = 'FUZZY WUZZY'
    tool.os.environ['FUZZY'] = 'WUZ'
    tool.os.environ['WUZZY'] = 'A BEAR'

    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    command = self.stub_subprocess.AddCommand(['/my/tool', 'arg1'])

    self.assertEqual(0, t.run(['arg1']))
    call_env = command.GetCallArgs()[1]['env']
    self.assertEqual(call_env['FUZZY'], 'WUZ')
    self.assertEqual(call_env['WUZZY'], 'A BEAR')
    self.assertEqual(call_env['BDK_PATH'], '/some/bdk/path')

  def test_product_out(self):
    """Ensures ANDROID_PRODUCT_OUT meets the contract from adb."""
    t = tool.ToolWrapper(self.store, self.product_path, '/my/tool')
    command = self.stub_subprocess.AddCommand(['/my/tool', 'arg1'])

    self.assertEqual(0, t.run(['arg1']))
    self.assertEqual(
        'product_path/out/out-somedevice/target/product/somedevice',
        command.GetCallArgs()[1]['env']['ANDROID_PRODUCT_OUT'])


class TestHostToolWrapper(ToolWrapperTest):

  def test_path(self):
    t = tool.HostToolWrapper(self.store, self.product_path, 'tool')
    self.assertEqual(
      'product_path/out/out-somedevice/host/linux-x86/bin/tool',
      t.path())

    t = tool.HostToolWrapper(self.store, self.product_path, 'fastboot',
                             arch='win-mips')
    self.assertEqual(
      'product_path/out/out-somedevice/host/win-mips/bin/fastboot',
      t.path())


class TestTargetToolWrapper(ToolWrapperTest):

  def test_path(self):
    t = tool.TargetToolWrapper(self.store, self.product_path, 'tool')
    self.assertEqual(
      'product_path/out/out-somedevice/target/product/somedevice/tool',
      t.path())

    t = tool.TargetToolWrapper(self.store, self.product_path, 'provision-dev')
    self.assertEqual(
      'product_path/out/out-somedevice/target/product/somedevice/provision-dev',
      t.path())
