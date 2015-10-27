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

"""Configure the environment for developing a product"""

import os

from cli import clicommand
from core import config
from core import product
from core import util

class Envsetup(clicommand.Command):
  """Emit the environment for the product in the CWD"""

  @staticmethod
  def Args(parser):
    # TODO(wad): Set the current version here.
    parser.add_argument('-p', '--product_path', default=util.GetProductDir(),
                        help='Path to the product')
    parser.add_argument('--generate', required=False, default=False,
                        action='store_true',
                        help='If true, outputs the envsetup.sh file')
    # TODO(wad): Add 'shell' argument to select a non-sh format.

  def Run(self, args):
    # As product_path will end up in the shell environment, we can't
    # rely on a relative path being safe for reinvocation.
    product_path = os.path.abspath(args.product_path)
    store = config.ProductStore(product_path)
    if not store.complete():
      # TODO(wad) what's the best way to recover for a user here?
      print "Product data store is incomplete. Product must be recreated."
      return 1
    env = product.Environment(store, product_path)
    if args.generate is False:
      print env.environment()
    else:
      print 'Generating envsetup.sh . . .'
      env.envsetup()
    return 0
