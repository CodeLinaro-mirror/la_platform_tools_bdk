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

"""Wraps the per-product built host tool"""

import argparse
import os

from cli import clicommand
from core import config
from core import util

class Tool(clicommand.Command):
  """Run a host tool for a given product"""
  TOOL_PATH_FMT = os.path.join('{0}', 'out', 'out-{1}',
                               'host', '{2}', 'bin', '{3}')

  def __init__(self, tool_path_fmt=TOOL_PATH_FMT):
    self._tool_path_format = tool_path_fmt
    super(Tool, self).__init__()

  @staticmethod
  def Args(parser):
    parser.add_argument('tool', choices=['adb', 'fastboot'],
                        help='Product host tool to execute')
    parser.add_argument('-p', '--product_path', default=util.GetProductDir(),
                        help='Path to the root of the product')
    parser.add_argument('args', nargs=argparse.REMAINDER,
                        help='Arguments to pass through to the tool')

  def Run(self, args):
    if args.product_path is None:
      print "Could not find the product directory."
      return 1

    store = config.ProductFileStore(args.product_path)
    # TODO(wad) Add arch detection.
    tool_path = self._tool_path_format.format(
      args.product_path, store['device'], 'linux-x86', args.tool)
    if not os.path.isfile(tool_path):
      print "The product must be built once prior to using %s." % args.tool
      return 1
    ret = os.system('%s %s' % (tool_path, util.AsShellArgs(args.args)))
    return util.GetExitCode(ret)
