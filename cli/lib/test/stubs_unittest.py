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

"""Unit tests for stubs.py."""

import unittest

from test import stubs

class StubOsTest(unittest.TestCase):
  def test_isolated_environ_1(self):
    """Make sure changes to os.environ won't bleed between tests.

    If os.environ is shared, this or test_isolated_environ_2() will fail.
    """
    os = stubs.StubOs()
    os.environ['foo'] = 'bar'
    self.assertEqual({'foo': 'bar'}, os.environ)

  def test_isolated_environ_2(self):
    os = stubs.StubOs()
    os.environ['abc'] = 'def'
    self.assertEqual({'abc': 'def'}, os.environ)
