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

"""Brunch util functions"""

import os
import string

import core

def GetBDKPath():
  """Find the base of the BDK"""
  core_path = os.path.dirname(core.__file__)
  return os.path.abspath(os.path.join(core_path,
      '..', '..', '..', '..', '..'))

def DictReplace(text, mapping):
  """Returns a |text| with all of |mapping|'s {{keys}} as values."""
  # This is not efficient or safe.
  t = text
  for key, value in mapping.iteritems():
    t = string.replace(t, '{{%s}}' % key, value)
  return t
