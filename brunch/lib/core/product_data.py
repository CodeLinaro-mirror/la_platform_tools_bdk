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

"""Product Configuration Wrapper"""

import os
from core import config


class ProductStore(config.Store):
  """Class containing brunch/build related product settings"""
  PRODUCT_DB = '.brunch_product.db'
  def __init__(self, product_path='./'):
    # Change the default db path.
    super(ProductStore, self).__init__(
      table='product',
      file_path=os.path.join(product_path, self.PRODUCT_DB))

  def complete(self):
    """Returns true if all expected properties are set"""
    return self.name and self.device and self.manufacturer and \
           self.buildtype and self.path and self.bdk_version and self.type

  @property
  def name(self):
    return self['product_name']

  @name.setter
  def name(self, value):
    self['product_name'] = value

  @property
  def manufacturer(self):
    return self['product_manufacturer']

  @manufacturer.setter
  def manufacturer(self, value):
    self['product_manufacturer'] = value

  @property
  def device(self):
    return self['product_device']

  @device.setter
  def device(self, value):
    self['product_device'] = value

  @property
  def path(self):
    return self['product_path']

  @path.setter
  def path(self, value):
    self['product_path'] = value

  @property
  def bdk_version(self):
    return self['product_bdk_version']

  @bdk_version.setter
  def bdk_version(self, value):
    self['product_bdk_version'] = value

  @property
  def type(self):
    return self['product_type']

  @type.setter
  def type(self, value):
    self['product_type'] = value

  @property
  def buildtype(self):
    return self['product_buildtype']

  @buildtype.setter
  def buildtype(self, value):
    self['product_buildtype'] = value
