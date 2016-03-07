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

"""Unittests for timing.py"""


import unittest

from core import timer
from metrics.data_types import timing
from test import stubs


class TimingTest(unittest.TestCase):

  def setUp(self):
    self.stub_time = stubs.StubTime()

    timer.time = self.stub_time

  def test_FromTimer(self):
    self.timer = timer.Timer('test_timer')
    self.timer.name = 'test_name'
    self.timer.label = 'test_label'
    self.timer.Start()
    self.stub_time.current_time = 12.3
    self.timer.Stop()

    hit = timing.Timing.FromTimer(self.timer)
    self.assertEqual(hit.category, 'test_name')
    self.assertEqual(hit.variable, 12)  # Variable is in s.
    self.assertEqual(hit.time, 12300)  # Time is in ms.
    self.assertEqual(hit.label, 'test_label')
