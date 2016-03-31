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


"""Functions for generating SELinux policy files."""


import glob
import os
import shutil
import subprocess
import sys
import tempfile

import error
from core import tool
from core import util


class Error(error.Error):
  """General SELinux-related failure."""


class SELinuxCommandError(Error):
  """Raised when an SELinux-related command fails."""


BRILLO_SEPOLICY_DIR = ['device/generic/brillo/sepolicy']
# TODO(b/27875860): Obtain these from BSP manifests or from the build system.
BOARD_SEPOLICY_DIRS = {
  'brilloemulator_x86_64': [
    'device/generic/brillo/brilloemulator/sepolicy',
    'device/generic/brillo/sepolicy',
    'device/generic/brillo/brilloemulator_x86_64/bsp/sepolicy',
  ],
  'dragonboard': [
    'device/qcom/dragonboard/sepolicy',
    'hardware/bsp/qcom/soc/msm8916/sepolicy',
    'hardware/bsp/qcom/soc/msm8916/prebuilts/sepolicy',
    'hardware/bsp/qcom/peripheral/wifi/wcn3620/sepolicy',
  ],
  'edison': [
    'device/intel/edison/sepolicy',
    'hardware/bsp/intel/soc/edison/sepolicy',
  ]
}

POLICYVERS = 29

MLS_SENS = 1
MLS_CATS = 1024

SEPOLICY_BUILD_FILES = [
  'security_classes',
  'initial_sids',
  'access_vectors',
  'global_macros',
  'neverallow_macros',
  'mls_macros',
  'mls',
  'policy_capabilities',
  'te_macros',
  'attributes',
  'ioctl_defines',
  'ioctl_macros',
  '*.te',
  'roles',
  'users',
  'initial_sid_contexts',
  'fs_use',
  'genfs_contexts',
  'port_contexts'
]

FC = 'file_contexts'

SEPOLICY_DIRS_FILE = "sepolicy_dirs.txt"


def _ExpandSepolicyPaths(base, dirs, files):
  """Generates all the possible combinations of '/base/dir/file'."""

  policy_files = []
  for filename in files:
    for d in dirs:
      policy_files.extend(glob.glob(os.path.join(base, d, filename)))

  return policy_files


def _RunM4(inputs, output, opts=[]):
  # TODO(jorgelo): Use HostToolWrapper once it's easier to redirect output.
  subprocess.check_call('m4 %s -s %s > %s' % (' '.join(opts),
                                              ' '.join(inputs),
                                              output),
                        shell=True)


def _RunSepolicyAnalyze(build_out, input_file, output_file):
  # Currently unused, keep for completeness. Will be included in the build soon.
  sepolicy_analize = tool.HostToolWrapper('sepolicy-analyze', build_out)


def GetBoardComboSepolicyDirs(target):
  """Dumps the BOARD_SEPOLICY_DIRS variable from the build."""
  cmds = ['cd "{}"'.format(util.GetOSPath(target.os_version)),
          '. build/envsetup.sh',
          'lunch "{}-{}"'.format(target.board, target.build_type),
          'get_build_var BOARD_SEPOLICY_DIRS']

  # Link all commands with && to exit immediately if one fails.
  cmdline = ' && '.join(cmds)

  try:
    output = subprocess.check_output(cmdline, shell=True,
                                     executable='bash',
                                     stderr=subprocess.STDOUT)
  except Exception as e:
    raise SELinuxCommandError(
        'Failed to get BOARD_SEPOLICY_DIRS: {}'.format(e))

  lines = output.splitlines()
  if len(lines) < 1:
    raise SELinuxCommandError(
        'Failed to get BOARD_SEPOLICY_DIRS: Output was empty')

  return lines[-1].strip().split()


def BuildSepolicy(target, platform_out, product_out):
  """Builds the main 'sepolicy' SELinux policy file.

  This needs to be built before attempting to build
  the 'file_contexts.bin' file.
  """
  interm_dir = tempfile.mkdtemp()
  runner = tool.HostToolRunner(platform_out)

  try:
    os_path = util.GetOSPath(target.os_version)
    main_sepolicy_dir = os.path.join(os_path, 'system', 'sepolicy')

    all_paths = [main_sepolicy_dir]
    all_paths.extend(BRILLO_SEPOLICY_DIR)
    all_paths.extend(BOARD_SEPOLICY_DIRS[target.board])

    policy_inputs = _ExpandSepolicyPaths(os_path, all_paths,
                                         SEPOLICY_BUILD_FILES)
    policy_conf = os.path.join(interm_dir, 'policy.conf')
    m4_opts = ['-D mls_num_sens=%s' % MLS_SENS,
               '-D mls_num_cats=%s' % MLS_CATS,
               '-D target_build_variant=%s' % target.build_type]
    _RunM4(policy_inputs, policy_conf, m4_opts)

    sepolicy_path = os.path.join(product_out, 'root', 'sepolicy')
    runner.run('checkpolicy',
                         ('-M -c %d -o %s %s' % (
                          POLICYVERS, sepolicy_path, policy_conf)).split())
  finally:
    shutil.rmtree(interm_dir, ignore_errors=True)


def BuildFileContexts(target, platform_out, product_out):
  """Builds the 'file_contexts.bin' SELinux policy file.

  This requires a valid 'sepolicy' file in |product_out|.
  """
  interm_dir = tempfile.mkdtemp()
  runner = tool.HostToolRunner(platform_out)

  try:
    os_path = util.GetOSPath(target.os_version)

    fc_local = os.path.join(interm_dir, 'file_contexts.local.tmp')
    fc_device = os.path.join(interm_dir, 'file_contexts.device.tmp')
    fc_device_sorted = os.path.join(interm_dir,
                                    'file_contexts.device.sorted.tmp')
    fc_concat = os.path.join(interm_dir, 'file_contexts.concat.tmp')

    target_root_out = os.path.join(product_out, 'root')
    filecontextsdotbin = os.path.join(target_root_out, 'file_contexts.bin')

    main_sepolicy_dir = os.path.join(os_path, 'system', 'sepolicy')
    main_fc = os.path.join(main_sepolicy_dir, FC)

    _RunM4([main_fc], fc_local)
    board_sepolicy_dirs = BRILLO_SEPOLICY_DIR
    board_sepolicy_dirs.extend(BOARD_SEPOLICY_DIRS[target.board])

    _RunM4(_ExpandSepolicyPaths(os_path, board_sepolicy_dirs, [FC]), fc_device)
    sepolicy_path = os.path.join(target_root_out, 'sepolicy')
    runner.run('checkfc', ['-e', sepolicy_path, fc_device])
    runner.run('fc_sort', [fc_device, fc_device_sorted])

    _RunM4([fc_local, fc_device_sorted], fc_concat)
    runner.run('checkfc', ['-e', sepolicy_path, fc_concat])
    runner.run('sefcontext_compile', ['-o', filecontextsdotbin, fc_concat])
  finally:
    shutil.rmtree(interm_dir, ignore_errors=True)
