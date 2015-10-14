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
"""Reads the manifest file into a dictionary."""

import json
import os

import package

MANIFEST_FILE = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                             "manifest.json")

def Read():
  manifest = []
  with open(MANIFEST_FILE) as f:
    manifest = json.load(f, object_hook=package.AsPackage)
  return manifest
