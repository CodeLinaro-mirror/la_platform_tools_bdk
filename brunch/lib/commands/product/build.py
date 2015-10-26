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

import argparse
import os

from cli import clicommand
from core import config
from core import util

class Build(clicommand.Command):
  """Build a product project from the current directory"""

  @staticmethod
  def Args(parser):
    parser.add_argument('-s', '--submodule', action='store_true',
                        help='Build the submodule in the current directory')
    parser.add_argument('-p', '--product_path', default=util.GetProductDir(), required=False,
                        help='Path to the root of the product')
    parser.add_argument('-b', '--buildtype', default=None, required=False,
                        choices=['eng', 'userdebug', 'user'],
                        help='Override the configured type of build to perform')
    parser.add_argument('make_args', nargs=argparse.REMAINDER,
                        help='Arguments to pass through to make')

  def Run(self, args):
    sdk_path = util.GetBDKPath()

    store = config.ProductStore(args.product_path)

    # Pull the buildtype from the config if it is not overridden.
    if args.buildtype is None:
      args.buildtype = store.buildtype

    no_java = ''
    if store.java != '1':
      no_java = 'BRILLO_NO_JAVA=1'

    # This should only happen if the ProductStore is incomplete.
    if args.buildtype is None:
      args.buildtype = 'eng'

    # Don't pass along the first '--' since it was meant for argparse.
    args.make_args.count('--') and args.make_args.remove('--')

    if args.submodule == True:
       print "Building submodule only . . ."
       ret = os.system('make -f %s/tools/bdk/build/wrap-product.mk %s ' \
                       'HERE="%s" ENVCMD=mm BUILDTYPE=%s %s' %
                       (sdk_path, no_java, os.getcwd(), args.buildtype,
                        util.AsShellArgs(args.make_args)))
    else:
       # Change to the product path and build the whole product.
       ret = os.system('cd %s;make -f %s/tools/bdk/build/wrap-product.mk %s BUILDTYPE=%s %s' %
                       (args.product_path, sdk_path, no_java, args.buildtype,
                        util.AsShellArgs(args.make_args)))
    return util.GetExitCode(ret)
