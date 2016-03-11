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


"""Unit tests for clicommand.py."""


import unittest

from bsp import manifest_stub
from cli import clicommand
from core import util
from project import target_stub
from test import stubs


class CliCommandTest(unittest.TestCase):

  _BSP = 'devicename'
  _UNAVAILABLE_BSP = 'unavailable'

  def setUp(self):
    self.stub_manifest = manifest_stub.StubManifestGenerator()
    self.stub_util = stubs.StubUtil()

    clicommand.manifest = self.stub_manifest
    clicommand.util = self.stub_util

    # Create a fake Device with status == INSTALLED and mock out
    # manifest.Manifest.FromJson to return it.
    self.stub_manifest.Manifest.from_json_devices = {
      self._BSP: True,
      self._UNAVAILABLE_BSP : False}

    self.command = clicommand.Command()
    self.target = target_stub.StubTarget(name='test_target', os='brillo',
                                         os_version=self.stub_util.GetOSVersion(),
                                         board=self._BSP,
                                         board_version='ignored')

  def test_validate_valid(self):
    self.command.ValidateTarget(self.target)
    self.command.ValidateTarget(self.target, os=False)
    self.command.ValidateTarget(self.target, board=False)
    self.command.ValidateTarget(self.target, os=False, board=False)

  def test_validate_invalid_os(self):
    self.target.os = 'not_brillo'
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target)
    self.command.ValidateTarget(self.target, os=False)
    with self.assertRaises(clicommand.ValidationError):
      # Even if we ignore download state, the os still is invalid.
      self.command.ValidateTarget(self.target, os_downloaded=False)
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target, board=False)
    self.command.ValidateTarget(self.target, os=False, board=False)

  def test_validate_invalid_bsp(self):
    self.target.board = 'not_a_bsp'
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target)
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target, os=False)
    self.command.ValidateTarget(self.target, board=False)
    with self.assertRaises(clicommand.ValidationError):
      # Even if we ignore download state, the bsp still doesn't exist.
      self.command.ValidateTarget(self.target, board_downloaded=False)
    self.command.ValidateTarget(self.target, os=False, board=False)

  def test_validate_os_not_downloaded(self):
    self.target.os_version = 'not_a_version'
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target)
    self.command.ValidateTarget(self.target, os_downloaded=False)
    # Doesn't matter if os_downloaded is True as long as os is False
    self.command.ValidateTarget(self.target, os=False, os_downloaded=True)
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target, board=False)
    self.command.ValidateTarget(self.target, os=False, board=False)

  def test_validate_bsp_not_downloaded(self):
    self.target.board = self._UNAVAILABLE_BSP
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target)
    with self.assertRaises(clicommand.ValidationError):
      self.command.ValidateTarget(self.target, os=False)
    self.command.ValidateTarget(self.target, board_downloaded=False)
    # Doesn't matter if board_downloaded is True as long as board is False
    self.command.ValidateTarget(self.target, board=False, board_downloaded=True)
    self.command.ValidateTarget(self.target, os=False, board=False)
