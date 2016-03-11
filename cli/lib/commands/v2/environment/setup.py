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
from environment import toolchain_util
from project import common
from project import project_spec


class Setup(clicommand.Command):
  """Sets up a sysroot in the given directory"""

  @staticmethod
  def Args(parser):
    Setup.AddProductArgs(parser)
    parser.add_argument('--pkgconfig_csv',
                        help=('The path to a csv file describing packages for '
                              'the sysroot. The first line is skipped.'),
                        default=util.GetDevToolsPath('pkgconfig',
                                                     'packages.csv'))
    parser.add_argument('-o', '--output_dir',
                        help='The directory to setup the sysroot under.',
                        default=util.GetBDKPath('prebuilts', 'bdk', 'current',
                                                'platforms'))
    # TODO(arihc)(b/27073102): determine arch and vendor
    #   based on board.
    parser.add_argument('vendor', help=('The vendor of the target '
                                        'board for the sysroot.'))
    parser.add_argument('arch', help='The target architecture for the sysroot.')

  def Run(self, args):
    """Sets up a sysroot and toolchain.

    Returns:
      0 if successful, an exit code otherwise.
    """
    try:
      spec = project_spec.ProjectSpec.from_xml(args.specification)
    except (IOError, common.LoadError) as e:
      print 'Error parsing product spec {}: {}'.format(args.specification, e)
      return 1
    try:
      target = spec.get_target(args.target)
    except KeyError as e:
      print e
      return 1

    try:
      self.ValidateTarget(target)
    except clicommand.ValidationError as e:
      print 'Target "{}" is invalid: {}'.format(target.name, e)
      return 1

    # TODO(b/27385334): maybe toolchain/sysroot setup should really be different
    #   commands, with a helper command that invokes both. Alternatively,
    #   they could work together better such as by adding the necessary flags
    #   to use the sysroot into the tools.

    # Check args.
    product_out = os.path.join(spec.config.cache_dir, 'target', 'product',
                               target.board)
    if not os.path.isdir(product_out):
      print ('Could not find platform build output "{}". '
             'You must run\n'
             '  bdk build platform\n'
             'before you set up your build environment.').format(product_out)
      return 1
    if not args.arch in sysroot_util.SysrootUtil.DEFAULT_ARCH_INCLUDES:
      print 'Unknown architecture: {0}'.format(args.arch)
      return 1
    if not os.path.isfile(args.pkgconfig_csv):
      print 'No such file: {0}'.format(args.pkgconfig_csv)
      return 1
    try:
      host_arch = util.GetHostArch()
    except util.HostUnsupportedArchError:
      print 'The BDK environment only supports setup on Linux machines.'
      return 1

    # Basic values.
    shared_libs = os.path.join(product_out, 'obj', 'lib')
    static_libs = os.path.join(product_out, 'obj', 'STATIC_LIBRARIES')

    major_version = target.os_version.split('.')[0]
    # TODO(b/27458309): determine an actual location for this.
    board_packages = util.GetBDKPath('device', args.vendor, target.board,
                                     'developer', 'packages.csv')
    sysroot_path = os.path.join(args.output_dir,
                                'brillo-' + major_version,
                                'arch-' + args.arch)
    toolchain_path = os.path.join(args.output_dir,
                                  'brillo-' + major_version,
                                  'tools',
                                  host_arch,
                                  args.arch,
                                  'bin')

    # Generate the sysroot.
    if os.path.exists(sysroot_path):
      print ('Not generating sysroot: '
             'something already exists at {0}.').format(sysroot_path)
    else:
      brillo_sysroot = sysroot.Sysroot(sysroot_path)
      setup_util = sysroot_util.SysrootUtil(brillo_sysroot)
      # Setup from a base, add libs.
      try:
        setup_util.SetupBaseSysroot(args.arch, shared_libs, static_libs)
        setup_util.AddSharedLibsFromCSV(shared_libs, args.pkgconfig_csv)
        # Add board libs, if any
        if os.path.isfile(board_packages):
          setup_util.AddSharedLibsFromCSV(shared_libs, board_packages,
                                          suffix=target.board)

        print 'To use additional libraries, use `pkg-config --libs --cflags [libname ...]`'
        print ('Be sure to\n'
               '  export PKG_CONFIG_SYSROOT_DIR={0}\n'
               '  export PKG_CONFIG_LIBDIR={1}').format(
                 brillo_sysroot, brillo_sysroot.Path(setup_util.PC_DIR))
      except Exception as e:
        print 'Failed to set up sysroot: {0}'.format(e)
        brillo_sysroot.Destroy()

    # Generate toolchain.
    if os.path.exists(toolchain_path):
      print ('Not generating toolchain: '
             'something already exists at {0}.').format(toolchain_path)
    else:
      try:
        os.makedirs(toolchain_path)
        toolchain_util.GenerateToolchain(host_arch, args.arch, toolchain_path)
      except Exception as e:
        print 'Failed to set up toolchain: {0}'.format(e)
        shutil.rmtree(toolchain_path)

    return 0
