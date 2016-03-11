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


"""A stub for the Target class."""


class StubTarget(object):
  def __init__(self, name='', os='', os_version='',
               board='', board_version='', build_type='',
               origin='test_target_origin'):
    self.name = name
    self.os = os
    self.os_version = os_version
    self.board = board
    self.board_version = board_version
    self.build_type = build_type
    self.origin = origin
