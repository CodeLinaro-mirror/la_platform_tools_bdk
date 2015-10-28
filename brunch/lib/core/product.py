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

from core import config
from core import product_templates
from core import util

class ProductCreatorError(Exception):
  pass

class ProductCreator(object):
  TYPES = ['empty', 'hello', 'ledflasher']
  def __init__(self, type, name, vendor, device):
    """Initializes the ProductCreators internal properties"""
    self._name = name
    self._config = None
    self._device = device
    self._type = type
    self._vendor = vendor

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

    # Populate the envsetup.sh file.
    env = Environment(self._config, self._name)
    env.envsetup()
    if self._type != 'empty':
      print 'The %s example can be found under \'%s\'' % (self._type, self._name)

  def _init_config(self):
    # Populate the configuration store
    self._config = config.ProductStore(self._name)
    self._config.name = self._name
    self._config.manufacturer = self._vendor
    self._config.device = self._device
    self._config.type = self._type
    self._config.buildtype = 'eng'
    self._config.bdk_version = util.GetBDKVersion()

  def _create_common(self):
    paths = [ self._name, os.path.join(self._name, 'out'), \
              os.path.join(self._name, 'src') ]
    for path in paths:
      if not os.path.exists(path):
        os.makedirs(path)
    self._init_config()

    with open(os.path.join(self._name, 'AndroidProducts.mk'), 'w') as f:
      f.write(product_templates.ANDROIDPRODUCTS_MK.substitute(
        self._config.dict()))

  def _create_hello(self):
    self._create_common()
    helloservice_path = os.path.join(os.path.join(self._name, 'src'), 'helloservice')
    os.makedirs(helloservice_path)
    with open(os.path.join(self._name, ('%s.mk' % self._name)), 'w') as f:
      f.write(product_templates.HELLO_WORLD_MK.substitute(self._config.dict()))
    with open(os.path.join(helloservice_path, 'Android.mk'), 'w') as f:
      f.write(product_templates.SRC_HELLOSERVICE_ANDROID_MK.substitute(
        self._config.dict()))
    with open(os.path.join(helloservice_path, 'helloservice.cpp'), 'w') as f:
      f.write(product_templates.SRC_HELLOSERVICE_HELLOSERVICE_CPP.substitute(
        self._config.dict()))

  def _create_empty(self):
    """Creates a subdirectory for the product and creates templates"""
    self._create_common()
    with open(os.path.join(self._name, ('%s.mk' % self._name)), 'w') as f:
      f.write(product_templates.PRODUCT_MK.substitute(self._config.dict()))

  def _create_ledflasher(self):
    bdk_path = util.GetBDKPath()
    # Recursively copy the example.
    # The only reason the example can work with a copy in tree is that we do not
    # symlink in the product tree during the per-product build. If that changes,
    # then ledflasher will need to be generated from a template.
    shutil.copytree(os.path.join(bdk_path, 'product',
                                 'google', 'example-ledflasher'),
                    self._name,
                    False, # don't follow symlinks
                    shutil.ignore_patterns('.git'))
    # Update the product.mk to reflect the name and board
    os.unlink(os.path.join(self._name, 'ledflasher.mk'))
    self._create_common()
    with open(os.path.join(self._name, ('%s.mk' % self._name)), 'w') as f:
      f.write(product_templates.LEDFLASHER_MK.substitute(
                self._config.dict()))


class Environment(object):
  """This class is used to generate a shell environment meant to streamline
     the use of the BDK while keeping it familiar to Android device developers.

     Note: None of the templates other than ENVSETUP should contain single
           quotes ('). If they do, it will break during sourcing of envsetup.sh.
  """

  def __init__(self, config, product_dir=util.GetProductDir()):
    self._config = config
    self._product_dir = product_dir

  def banner(self):
    """Return the banner to be printed after envsetup.sh is sourced"""
    bdk_path = util.GetBDKPath()
    bdk_version = util.GetBDKVersion()
    bdk_warning = ''
    # TODO(wad) implement this.
    if self._config.bdk_version < bdk_version:
      bdk_warning = 'BDK versions differ. Run envupdate to update.'
    return product_templates.BDK_BANNER.substitute(
       self._config.dict(),
       bdk_version=bdk_version,
       bdk_path=bdk_path,
       bdk_warning=bdk_warning)

  def exports(self):
    """Export shell environment variables for calling dev tools"""
    bdk_path = util.GetBDKPath()
    return product_templates.ENV_EXPORTS.substitute(
      self._config.dict(),
      bdk_path=bdk_path,
      product_path=self._product_dir,
      brunch_path=os.path.join(bdk_path, 'tools', 'bdk', 'brunch'),
      target_out=os.path.join(self._product_dir, 'out',
      'out-%s' % (self._config.device),
      'target', 'product', self._config.device)
    )

  def aliases(self):
    """Wrap brunch commands with shell functions"""
    return product_templates.ENV_ALIASES.substitute(
      self._config.dict(), product_path=self._product_dir)

  def environment(self):
    """Returns a complete shell environment for product development"""
    return self.banner() + self.exports() + self.aliases()

  def envsetup(self):
    """Generates a file which will run brunch product envsetup"""
    bdk_path = util.GetBDKPath()
    bdk_version = util.GetBDKVersion()
    with open(os.path.join(self._product_dir, 'envsetup.sh'), 'w') as f:
      f.write(product_templates.ENVSETUP.substitute(
        self._config.dict(), bdk_path=bdk_path,
        product_path=self._product_dir))
