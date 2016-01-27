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

"""Set up a sysroot."""

import os

from cli import clicommand
from core import util
from environment import sysroot
from environment import sysroot_util

class Setup(clicommand.Command):
  """Sets up a sysroot in the given directory"""

  @staticmethod
  def Args(parser):
    parser.add_argument('--pkgconfig_csv',
                        help=('The path to a csv file describing packages for the sysroot. '
                              'The first line is skipped.'),
                        default=util.GetDevToolsPath('pkgconfig', 'packages.csv'))
    parser.add_argument('-o', '--output_dir',
                        help='The directory to setup the sysroot under.',
                        default=util.GetBDKPath('prebuilts', 'bdk', 'current', 'platforms'))
    # TODO(arihc)(b/27073102): determine board based on product, arch and vendor based on board.
    parser.add_argument('vendor', help='The vendor of the target board for the sysroot.')
    parser.add_argument('board', help='The target board for the sysroot.')
    parser.add_argument('arch', help='The target architecture for the sysroot.')

  def Run(self, args):
    """Sets up a sysroot.

    In the event of failure, the directory will be cleared.

    Returns:
      0 if successful, an exit code otherwise.
    """
    # Basic values.
    shared_libs = util.GetBDKPath('out', 'target', 'product', args.board, 'obj', 'lib')
    static_libs = util.GetBDKPath('out', 'target', 'product', args.board, 'obj', 'STATIC_LIBRARIES')
    major_version = util.GetBDKVersion().split('.')[0]
    # TODO(arihc): determine an actual location for this.
    board_packages = util.GetBDKPath('device', args.vendor, args.board, 'developer', 'packages.csv')
    sysroot_path = os.path.join(args.output_dir,
                                'brillo-' + major_version,
                                'arch-' + args.arch)

    # Check args.
    if not args.arch in sysroot_util.SysrootUtil.DEFAULT_ARCH_INCLUDES:
      print 'Unknown architecture: {0}'.format(args.arch)
      return 1
    if not os.path.isfile(args.pkgconfig_csv):
      print 'No such file: {0}'.format(args.pkgconfig_csv)
      return 1
    if os.path.exists(sysroot_path):
      print ('Something already exists at {0}. '
             'Please remove it and try again.').format(sysroot_path)
      return 1

    # Generate the sysroot.
    brillo_sysroot = sysroot.Sysroot(sysroot_path)
    setup_util = sysroot_util.SysrootUtil(brillo_sysroot)
    # Setup from a base, add libs.
    try:
      setup_util.SetupBaseSysroot(args.arch, shared_libs, static_libs)
      setup_util.AddSharedLibsFromCSV(shared_libs, args.pkgconfig_csv)
      # Add board libs, if any
      if os.path.isfile(board_packages):
        setup_util.AddSharedLibsFromCSV(shared_libs, board_packages, suffix=args.board)
    except Exception as e:
      print 'Failed to set up sysroot: {0}'.format(e)
      brillo_sysroot.Destroy()
      return 1

    print 'To use additional libraries, use `pkg-config --libs --cflags [libname ...]`'
    print ('Be sure to\n'
           '  export PKG_CONFIG_SYSROOT_DIR={0}\n'
           '  export PKG_CONFIG_LIBDIR={1}').format(
             brillo_sysroot, brillo_sysroot.Path(setup_util.PC_DIR))
    return 0
