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
from core import util

class Build(clicommand.Command):
  """Build a product project from the current directory"""

  @staticmethod
  def Args(parser):
    parser.add_argument('-s', '--submodule', action='store_true',
                        help='Build the submodule in the current directory')
    parser.add_argument('-m', '--makeflags', default='', required=False,
                        help='Make flags to passthrough')
    parser.add_argument('-b', '--buildtype', default='eng', required=False,
                        choices=['eng', 'userdebug', 'user'],
                        help='Type of build to perform')

  def Run(self, args):
    sdk_path = util.GetBDKPath()
    if args.submodule == True:
       print "Building submodule only . . ."
       os.system('make -f %s/tools/bdk/build/wrap-product.mk mm BUILDTYPE=%s %s' %
                 (sdk_path, args.buildtype, args.makeflags))
    else:
       os.system('make -f %s/tools/bdk/build/wrap-product.mk BUILDTYPE=%s %s' %
                 (sdk_path, args.buildtype, args.makeflags))
