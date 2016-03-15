#
# Copyright (C) 2016 The Android Open Source Project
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

"""Set up an image spec."""

from __future__ import print_function

import argparse
import os
import string

from bsp import manifest
from cli import clicommand
from commands import bsp
from core import util


IMAGE_SPEC_TEMPLATE = """\
<bdk-config>
  <!-- An example pack named "{productname}" in the namespace "sample".
       This pack requires the brillo core, then copies the contents of
       service/{productname}/bin/ to the /system/bin/ folder of the output
       image. -->
  <packs namespace="sample">
    <pack name="{productname}">
      <!-- Example rules to require brillo core and copy binaries to the image.
      <requires pack="os.core"/>
      <copy recurse="true" from="service/{productname}/bin/" to="/system/bin/"/>
      -->
    </pack>
  </packs>

  <targets>
    <target pack="sample.{productname}" os="{os}" board="{board}"
            build="userdebug"/>
  </targets>
</bdk-config>
"""

class Init(clicommand.Command):
  """Create an image spec in the current directory."""

  @staticmethod
  def Args(parser):
    parser.add_argument('--board', required=True,
                        help='The board model.')
    parser.add_argument('--os',
                        default='brillo.{}'.format(util.GetBDKVersion()),
                        help='The OS version.')
    parser.add_argument('--productname', default='foo',
                        help=('The product name.  This should match the '
                              'name of the folder on the filesystem.'))

  def Run(self, args):
    # TODO(b/27500723): Check if the BSP is installed with a given BDK that
    #     matches the args.os, rather than using just the current BDK.
    bsp_manifest = manifest.Manifest.FromJson(bsp.DEFAULT_MANIFEST_FILE,
                                              util.GetBDKPath())
    if not bsp_manifest.IsBspAvailable(args.board):
      print('The {} BSP is not installed.'.format(args.board))
      print(
          'Use `bdk bsp download {}` to download and install it.'.format(
              args.board))

    sample = IMAGE_SPEC_TEMPLATE.format(
        board=args.board, os=args.os, productname=args.productname)

    filename = os.path.join(os.getcwd(), '{}.xml'.format(args.productname))
    if os.path.isfile(filename):
      choice = util.GetUserInput('The file {} already exists.  Do you wish to '
                                 'overwrite it?\n'
                                 '(y/N) ').strip().upper()
      if not choice or choice != 'Y':
        print('Image spec not written.  Exiting.')
        return 1

    try:
      with open(filename, 'w') as f:
        print(sample, file=f)
      print('Sample image spec written to: {}.'.format(filename))
    except IOError as e:
      print('Unable to write to file {}.'.format(filename))
      print('Error: {}'.format(e))
      return 1

    return 0
