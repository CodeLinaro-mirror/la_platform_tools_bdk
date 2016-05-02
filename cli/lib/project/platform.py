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


"""An object representing a Platform (OS + BSP combination)."""


import os

from bsp import manifest
from core import user_config
from core import util
from project import common


BUILD_TYPES = ('user', 'userdebug', 'eng')


# Note: this should be kept in sync with
#   commands.environment.setup.SAMPLE_MAKEFILE_TEMPLATE
PLATFORM_CACHE_FORMAT = os.path.join('{user_configured_platform_cache}',
                                     '{os_namespace}',
                                     '{board_namespace}')


class Error(common.Error):
    """General Error for targets."""


class OsError(Error):
    """Raised when there is a problem with the specified os/version."""
    description = 'Invalid OS'


class BoardError(Error):
    """Raised when there is a problem with the specified board/version."""
    description = 'Invalid board'


class BuildTypeError(Error):
    """Raised when an invalid build type is specified."""
    description = 'Invalid build type'


class NotDownloadedError(Error):
    """Raised when the specified OS or BSP isn't downloaded."""
    description = 'Missing download'


class Platform(object):
    """A (read-only) OS + BSP combination.

    Initialization raises an Error if an invalid OS, board, or build_type
    is requested.
    """

    def __init__(self, os_name='', os_version='', board='', board_version='',
                 build_type=''):
        """Initialize a Platform.

        Args:
          os_name: The name of the OS for this platform. Must be "brillo".
          os_version: The version of the OS for this platform.
          board: The name of the board for this platform.
          board_version: The version of the board for this platform.
          build_type: The type of build for this platform. Must be one of
              the designated platform.BUILD_TYPES.

        Raises:
          OsError: If the OS requested is invalid.
          BoardError: If the board requested is invalid.
          BuildTypeError: If the build type requested is invalid.
        """
        # OS.
        if os_name != 'brillo':
            raise OsError('"{}" ("brillo" is the only supported '
                          'operating system).'.format(os_name))
        if os_version != util.GetOSVersion():
            # Eventually we will support multiple OS versions,
            # at which point this check should just confirm that
            # the requested version exists, and an additional check
            # should be added to verify_downloaded().
            raise OsError('version {} ({} is the only supported '
                          'OS version).'.format(
                              util.GetOSVersion(), os_version))
        self._os = os_name
        self._os_version = os_version

        # Board.
        self._board = board
        self._board_version = board_version
        self._device = None
        # Init device raises a BoardError if it can't get the device.
        self._init_device()

        # TODO(b/27654613): Check OS and board compatibility.

        # Build type.
        if build_type not in BUILD_TYPES:
            raise BuildTypeError('{} (acceptable values are {}).'.format(
                build_type, BUILD_TYPES))
        self._build_type = build_type

        # Helper variable.
        self._cache_path = PLATFORM_CACHE_FORMAT.format(
            user_configured_platform_cache=(
                user_config.USER_CONFIG.platform_cache),
            os_namespace=self.os_namespace,
            board_namespace=self.board_namespace)

    def _init_device(self):
        """Initialize the bsp.Device associated with this Target.

        Raises:
            BoardError: If the target board and version is not in the manifest.
        """
        bsp_manifest = manifest.Manifest.from_json()
        device = bsp_manifest.devices.get(self.board)
        if not device:
            raise BoardError('unrecognized name "{}". Run `bdk bsp list` '
                             'to see available boards.'.format(
                                 self.board))
        if device.version != self.board_version:
            raise BoardError('version {} ({} is the only available '
                             'version for {}).'.format(
                self.board_version, device.version, self.board))
        self._device = device

    @property
    def os(self):
        return self._os

    @property
    def os_version(self):
        return self._os_version

    @property
    def os_namespace(self):
        return '{}.{}'.format(self.os, self.os_version)

    @property
    def board(self):
        return self._board

    @property
    def board_version(self):
        return self._board_version

    @property
    def board_namespace(self):
        return '{}.{}'.format(self.board, self.board_version)

    @property
    def build_type(self):
        return self._build_type

    @property
    def device(self):
        return self._device

    @property
    def build_cache(self):
        return self.cache_path(self.build_type)

    @property
    def product_out_cache(self):
        return os.path.join(self.build_cache, 'target', 'product', self.board)

    @property
    def toolchain(self):
        return self.cache_path('toolchain')

    @property
    def sysroot(self):
        return self.cache_path('sysroot')

    def cache_path(self, *relpath):
        return os.path.join(self._cache_path, *relpath)

    def os_path(self, *relpath):
        # TODO(b/28527859): implemented here instead of wrapping.
        return util.GetOSPath(self.os_version, *relpath)

    def linked(self):
        return self.device.linked(self.os_version)

    def verify_downloaded(self):
        """Checks that a platform is downloaded.

        Raises:
            NotDownloadedError: If the platform isn't downloaded.
        """
        # TODO
        # Check that the known OS version matches the desired version.

        # Check that the BSP is downloaded.
        if not self.device.is_available():
            raise NotDownloadedError(
                'Board Support Package for "{0}". '
                'Run `bdk bsp download {0}`.'.format(self.board))
