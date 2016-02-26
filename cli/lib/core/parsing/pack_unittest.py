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

"""Tests for pack.py"""


import unittest


from core.parsing.pack import Pack


class PackTest(unittest.TestCase):
  def setUp(self):
    self.ns = 'old.name.space'
    self.p = Pack(self.ns, 'my_pack')

  def tearDown(self):
    pass


class TestAlias(PackTest):
  def test_alias_empty(self):
    new_ns = 'new.name.space'
    self.assertNotEqual(self.p.namespace, new_ns)
    self.p.alias(new_ns)
    self.assertEqual(self.p.namespace, new_ns)

  def test_alias_requires_matches(self):
    required = '{}.foo1'.format(self.ns)
    new_ns = 'new.name.space'
    expected = ['{}.foo1'.format(new_ns)]
    self.p.requires.append(required)
    self.assertEqual(self.p.requires, [required])
    self.p.alias(new_ns)
    self.assertEqual(self.p.requires, expected)
