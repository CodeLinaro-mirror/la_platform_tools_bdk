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

"""Get/set product configuration"""

import os

from cli import clicommand
from core import config
from core import util

class Config(clicommand.Command):
  """Get/Set properties for a product"""

  @staticmethod
  def Args(parser):
    parser.add_argument('-p', '--product_path', default=util.GetProductDir(),
                        help='Path to the root of the product')
    parser.add_argument('property', nargs='?',
                        choices=config.ProductStore.properties())
    parser.add_argument('value', nargs='?',
                        help='The value to assign to the property')

  def Run(self, args):
    if args.product_path is None:
      print ('Product configuration could not be found.\n' +
             'Run the following command to reconfigure the current path:\n' +
             '\tbrunch product reconfig')
      return 1

    store = config.ProductStore(args.product_path)

    if args.property is None:
      print 'Configuration:'
      for key in config.ProductStore.properties():
        print '  %s: %s' % (key, getattr(store, key))
      return 0

    if args.value is None:
      print getattr(store,args.property)
      return 0

    # TODO(wad,arihc) for all special types, add a subcommand.
    if args.property == 'java' and ['0','1'].count(args.value) != 1:
      print 'java can only be 0 or 1'
      return 1

    setattr(store, args.property, args.value)
    return 0
