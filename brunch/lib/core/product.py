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

"""Product Managment"""

import os
import shutil

from core import util
from core import product_templates

class ProductCreatorError(Exception):
  pass

class ProductCreator(object):
  TYPES = ['empty', 'hello', 'ledflasher']
  def __init__(self, type, name, vendor, device):
    """Initializes the ProductCreators internal properties"""
    self._name = name
    self._attrs = {
      'product.name' : name,
      'product.manufacturer' : vendor,
      'product.device' : device,
    }
    if type not in ProductCreator.TYPES:
      raise ProductCreatorError, 'invalid type \'%s\'' % type
    self._type = type
    self._create_func = getattr(self, '_create_%s' % self._type, None)


  def exists(self):
    """Returns true if a subdirectory with the product name exists"""
    try:
      return os.path.exists(self._name)
    except OSError:
      return false

  def create(self):
    """Creates a subdirectory for the product and creates templates"""
    if self._create_func is None:
      raise ProductCreatorError, 'internal inconsistency: invalid create_func'
    self._create_func()
    if self._type != 'empty':
      print 'The %s example can be found under \'%s\'' % (self._type, self._name)

  def _create_common(self):
    # TODO(wad) handle os, open exceptions.
    os.makedirs(self._name)
    os.makedirs(os.path.join(self._name, 'out'))
    os.makedirs(os.path.join(self._name, 'src'))

    with open(os.path.join(self._name, 'AndroidProducts.mk'), 'w') as f:
      f.write(util.DictReplace(product_templates.ANDROIDPRODUCTS_MK,
                               self._attrs))

  def _create_hello(self):
    self._create_common()
    helloservice_path = os.path.join(os.path.join(self._name, 'src'), 'helloservice')
    os.makedirs(helloservice_path)
    with open(os.path.join(self._name, ('%s.mk' % self._name)), 'w') as f:
      f.write(util.DictReplace(product_templates.HELLO_WORLD_MK,
                               self._attrs))
    with open(os.path.join(helloservice_path, 'Android.mk'), 'w') as f:
      f.write(util.DictReplace(product_templates.SRC_HELLOSERVICE_ANDROID_MK,
                               self._attrs))
    with open(os.path.join(helloservice_path, 'helloservice.cc'), 'w') as f:
      f.write(util.DictReplace(product_templates.SRC_HELLOSERVICE_HELLOSERVICE_CC,
                               self._attrs))

  def _create_empty(self):
    """Creates a subdirectory for the product and creates templates"""
    self._create_common()
    with open(os.path.join(self._name, ('%s.mk' % self._name)), 'w') as f:
      f.write(util.DictReplace(product_templates.PRODUCT_MK,
                               self._attrs))

  def _create_ledflasher(self):
    bdk_path = util.GetBDKPath()
    # Recursively copy the example.
    # The only reason the example can work with a copy in tree is that we do not
    # symlink in the product tree during the per-product build. If that changes,
    # then ledflasher will need to be generated from a template.
    shutil.copytree('%s/product/google/example-ledflasher' % bdk_path,
                    self._name,
                    False, # don't follow symlinks
                    shutil.ignore_patterns('.git'))
