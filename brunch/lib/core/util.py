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

PRODUCT_DB = '.brunch_product.db'

def GetBDKPath():
  """Find the base of the BDK"""
  core_path = os.path.dirname(core.__file__)
  return os.path.abspath(os.path.join(core_path,
      '..', '..', '..', '..', '..'))

USER_DB = os.path.join(GetBDKPath(), '.user_config.db')

def GetBDKVersion():
  """Find the BDK version"""
  # Cache the version.
  # TODO(wad) make this less hacky.
  if vars().get('bdk_version') is not None:
    return vars().get('bdk_version')
  core_path = os.path.dirname(core.__file__)
  version_path = os.path.abspath(os.path.join(core_path,
      '..', '..', '..', 'VERSION'))
  version = 0  # Default version.
  with open(version_path, 'r') as f:
    version = int(f.readline())
  vars()['bdk_version'] = version
  return version

def GetProductDir():
   """Walks from cwd upward to find the product root"""
   p = os.getcwd()
   while p != '/':
     if os.path.isfile(os.path.join(p, PRODUCT_DB)):
       return p
     p = os.path.abspath(os.path.join(p, '..'))
   return None
