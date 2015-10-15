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

"""Build a Product"""

import os

from cli import clicommand
from core import product_data
from core import util

class Build(clicommand.Command):
  """Build a product project from the current directory"""

  @staticmethod
  def Args(parser):
    parser.add_argument('-s', '--submodule', action='store_true',
                        help='Build the submodule in the current directory')
    parser.add_argument('-m', '--makeflags', default='', required=False,
                        help='Make flags to passthrough')
    parser.add_argument('-p', '--product_path', default=util.GetProductDir(), required=False,
                        help='Path to the root of the product')
    parser.add_argument('-b', '--buildtype', default=None, required=False,
                        choices=['eng', 'userdebug', 'user'],
                        help='Override the configured type of build to perform')

  def Run(self, args):
    sdk_path = util.GetBDKPath()

    # Pull the buildtype from the config if it is not overridden.
    if args.buildtype is None:
      config = product_data.ProductStore(args.product_path)
      args.buildtype = config.buildtype

    # This should only happen if the ProductStore is incomplete.
    if args.buildtype is None:
      args.buildtype = 'eng'

    if args.submodule == True:
       print "Building submodule only . . ."
       os.system('make -f %s/tools/bdk/build/wrap-product.mk mm BUILDTYPE=%s %s' %
                 (sdk_path, args.buildtype, args.makeflags))
    else:
       # Change to the product path and build the whole product.
       os.system('cd %s;make -f %s/tools/bdk/build/wrap-product.mk BUILDTYPE=%s %s' %
                 (args.product_path, sdk_path, args.buildtype, args.makeflags))
