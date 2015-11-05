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

"""Wraps provision-device"""

import argparse
import os

from cli import clicommand
from core import config
from core import util

class Provision(clicommand.Command):
  """Run provision-device for a given product"""

  @staticmethod
  def Args(parser):
    parser.add_argument('-p', '--product_path', default=util.GetProductDir(),
                        help='Path to the root of the product')
    parser.add_argument('args', nargs=argparse.REMAINDER,
                        help='Arguments to pass through to the tool')

  def Run(self, args):
    if args.product_path is None:
      print "Could not find the product directory."
      return 1

    store = config.ProductFileStore(args.product_path)
    tool_path = os.path.join(args.product_path, 'out', 'out-%s' % store['device'],
                            'target', 'product', store['device'], 'provision-device')
    # TODO(wad) Add arch detection.
    host_tools = os.path.join(args.product_path, 'out', 'out-%s' % store['device'],
                              'host', 'linux-x86', 'bin')
    if not os.path.isfile(tool_path):
      print "The product must be built once prior to using provision-device."
      return 1
    # We have to export the host tools because provision-device
    # expects them in its path.
    ret = os.system('export PATH=%s:$PATH; %s %s' %
                    (host_tools, tool_path, util.AsShellArgs(args.args)))
    return util.GetExitCode(ret)
