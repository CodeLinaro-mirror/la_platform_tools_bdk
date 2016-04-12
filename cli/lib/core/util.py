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

"""Bdk util functions"""


import os
import sys

from core import timer
import error


class Error(error.Error):
  """Base error for util module."""


class HostUnsupportedArchError(Error):
  """Raised when run on an unsupported host architecture."""


class PathError(Error):
  """Raised when an expected path can't be found."""


class OSVersionError(Error):
  """Raised when an invalid OS version is requested."""


_BDK_BASE = None

ANDROID_PRODUCTS_MK = 'AndroidProducts.mk'
PROJECT_SPEC_FILENAME = 'project.xml'


def GetBdkConfigDir():
  # pylint: disable=global-statement
  global _BDK_BASE
  if _BDK_BASE:
    return _BDK_BASE
  if os.environ.get('BRILLO_CONFIG_DIR'):
    path = os.environ['BRILLO_CONFIG_DIR']
    if not os.path.isdir(path):
      raise PathError('BRILLO_CONFIG_DIR is set but "{}" is not a dir.'.format(
          path))
  else:
    basedir = os.path.expanduser("~")
    path = os.path.join(basedir, '.brillo')
    if not os.path.isdir(path):
      os.makedirs(path)
  _BDK_BASE = path
  return path


METRICS_DB = os.path.join(GetBdkConfigDir(), 'metrics.db')
USER_DB = os.path.join(GetBdkConfigDir(), 'config.db')


def GetBDKPath(*relpath_args):
  """Find a path relative to the base of the BDK."""
  # We know this file is located in <bdk>/cli/lib/core/
  core_path = os.path.dirname(__file__)
  return os.path.abspath(os.path.join(core_path, '..', '..', '..',
                                      *relpath_args))


def GetBDKVersion():
  """Find the BDK version"""
  # Cache the version.
  # TODO(wad)(b/25952145) make this less hacky.
  if vars().get('bdk_version') is not None:
    return vars().get('bdk_version')
  version_path = GetBDKPath('VERSION')
  version = 0  # Default version.
  with open(version_path, 'r') as f:
    version = f.readline().strip()
  vars()['bdk_version'] = version
  return version


def GetOSVersion():
  """Find the OS version"""
  # TODO(b/27653682): Separate versions for OS & BDK.
  # Note: this function will be removed once OSes are downloaded like BSPs.
  #   At that point, code should check the manifest for available versions.
  return GetBDKVersion()


def GetOSPath(os_version, *relpath_args):
  """Find a path relative to the base of an OS.

  Raises:
    OSVersionError: The designated OS is not installed.
  """
  if os_version != GetOSVersion():
    raise OSVersionError('Brillo {} is not installed '
                         '(installed version is: {}, the BDK does not yet '
                         'support installing additional versions).'.format(
                             os_version, GetOSVersion()))
  # For now, the BDK is actually under the OS at <os>/tools/bdk,
  # so we can figure out where the OS is based on that.
  return GetBDKPath('..', '..', *relpath_args)


def DEPRECATED_GetDefaultOSPath(*relpath):
  """DEPRECATED - use GetOSPath.

  For use by legacy brunch commands without a target os version.
  """
  return GetOSPath(GetOSVersion(), *relpath)


def GetProductDir():
  """Walks from cwd upward to find the product root"""
  p = os.getcwd()
  while p != '/':
    if os.path.isfile(os.path.join(p, ANDROID_PRODUCTS_MK)):
      return p
    p = os.path.dirname(p)
  return None


PLATFORM_CACHE_FORMAT = GetBDKPath('platform_cache', '{os}.{os_version}',
                                   '{board}.{board_version}')


def GetPlatformCache(target, *relpath):
  return os.path.join(PLATFORM_CACHE_FORMAT.format(
      os=target.os, os_version=target.os_version, board=target.board,
      board_version=target.board_version), *relpath)


def GetPlatformBuildCache(target, *relpath):
  return GetPlatformCache(target, target.build_type, *relpath)


def GetAndroidProductOut(platform_build_out, board):
  """Returns the ANDROID_PRODUCT_OUT directory.

  Args:
    platform_build_out: root directory of the platform build output.
    board: board name.

  Returns:
    Path to the product build output directory.
  """
  return os.path.join(platform_build_out, 'target', 'product', board)


def FindProjectSpec():
  """Walks from cwd upward to find the project spec."""
  p = os.getcwd()
  while p != '/':
    f = os.path.join(p, PROJECT_SPEC_FILENAME)
    if os.path.isfile(f):
      return f
    p = os.path.dirname(p)
  return None


def AsShellArgs(args):
  # TODO(wad)(b/25952900) we should sanitize beyond just quotes.
  return ' '.join(['"%s"' % a.replace('"', '\\"') for a in args])


def GetExitCode(status):
  """Convert an os.wait status code to a shell return value"""
  if os.WIFEXITED(status):
    return os.WEXITSTATUS(status)
  if os.WIFSTOPPED(status):
    return 128+os.WSTOPSIG(status)
  if os.WIFSIGNALED(status):
    return 128+os.WTERMSIG(status)
  return 1


def GetUserInput(prompt):
  """Prompt a user for input and return the result.

  Also pauses all known running timers, so that their
  time doesn't include user thinking time.
  """
  print prompt
  sys.stdout.flush()
  timer.Timer.MassPauseRunningTimers()
  result = sys.stdin.readline()
  timer.Timer.ResumeMassPausedTimers()
  return result


def GetHostArch():
  """Returns the Android name of the host architecture.

  Raises:
    HostError: host architecture is not supported.
  """
  if os.uname()[0].lower() != 'linux':
    raise HostUnsupportedArchError('The BDK only supports Linux machines.')
  return 'linux-x86'
