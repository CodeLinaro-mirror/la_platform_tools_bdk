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

"""Build a System Image."""

import fileinput
import os
import subprocess
import tempfile

from cli import clicommand
from core import util
from environment import sysroot

class Image(clicommand.Command):
  """Build a system image for a product."""

  @staticmethod
  def Args(parser):
    parser.add_argument('-c', '--copy_dir',
                        help='Directory to copy product files from.',
                        default=None)
    parser.add_argument('board', help='The target board for the sysroot.')
    # TODO(arihc): get device and output dir automatically from image spec
    parser.add_argument('output', nargs='?', default='system.img',
                        help=('The destination of the output file. '
                              '(Default system.img)'))


  def Run(self, args):
    # Set some useful variables.
    host_arch = 'linux-x86'
    host_tools = util.GetBDKPath('out', 'host', host_arch, 'bin')
    product_out = os.path.join(args.out_dir, 'target', 'product', args.board)
    ret = -1

    # Check args.
    if not os.path.isdir(product_out):
      print ('Could not find platform build output "{}". '
             'You must run\n'
             '  bdk build platform\n'
             'before you can build an image.').format(product_out)
      return 1
    if not os.path.isdir(host_tools):
      print ('Could not find host tools directory ({0}) '
             'for host arch {1}.').format(host_tools, host_arch)
      return 1
    try:
      util.GetHostArch()
    except util.HostUnsupportedArchError:
      print 'The BDK only supports image generation on Linux machines.'
      return 1

    # Setup a build root.
    tmp_dir = tempfile.mkdtemp()
    build_root = sysroot.Sysroot(tmp_dir)
    try:
      # Combine the platform system and user product in <build_root>/system.
      build_root.AddDir(os.path.join(product_out, 'system'), 'system')
      if args.copy_dir:
        build_root.AddDir(args.copy_dir, 'system')

      # Add and update a copy of system_image_info.txt
      build_root.AddFile(os.path.join(product_out,
                                      'obj',
                                      'PACKAGING',
                                      'systemimage_intermediates',
                                      'system_image_info.txt'))
      for line in fileinput.input(build_root.Path('system_image_info.txt'),
                                  inplace=True):
        # We just want to change the selinux file contexts.
        if line.startswith('selinux_fc'):
          # For now, use the file context generated during the build.
          # TODO(b/27409446): use a different generated file_contexts.bin
          #   based on system image spec.
          line = 'selinux_fc=' + os.path.join(product_out,
                                              'root',
                                              'file_contexts.bin')
        print line
    except IOError as e:
      print 'Failed to generate build root: {0}'.format(e)
      build_root.Destroy()
      return 1
    except Exception as e:
      # Still want to clean up if we encounter surprise errors.
      build_root.Destroy()
      raise e


    # Build an image from the build root.
    try:
      os.environ['PATH'] += os.pathsep + host_tools
      ret = subprocess.call(['python',
                             util.GetBDKPath('build',
                                             'tools',
                                             'releasetools',
                                             'build_image.py'),
                             build_root.Path('system'),
                             os.path.join(tmp_dir, 'system_image_info.txt'),
                             args.output,
                             product_out])
    except Exception as e:
      # Still want to clean up if we encounter surprise errors.
      build_root.Destroy()
      raise e

    # We've made our image, dismantle the build root and return.
    build_root.Destroy()
    return ret
