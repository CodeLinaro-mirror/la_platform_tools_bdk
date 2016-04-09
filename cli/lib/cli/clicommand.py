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


"""BDK CLI command classes."""


from bsp import manifest
from core import timer
from core import util
import error
from metrics import metrics_util
from metrics.data_types import timing
from project import common
from project import project_spec


GENERIC_ERROR = 1


class Error(error.Error):
  pass


class SpecError(Error):
  """Raised when there is a problem with a product spec."""


class TargetError(Error):
  """"Raised when an invalid target is given."""


class ValidationError(Error):
  """Raised when specified values are confirmed to be invalid."""


class NotDownloadedError(ValidationError):
  """Raised when a specified target OS or BSP isn't downloaded."""


class CompatibilityError(ValidationError):
  """Raised when a specified target OS and BSP aren't compatible."""


# pylint: disable=abstract-class-not-used
class Command(object):

  # Any subclass that wants to capture all remaining args should override
  # this with the desired arg (name, description) tuple. Do not use
  # argparse.REMAINDER directly as it has some unexpected behaviors.
  remainder_arg = None

  @staticmethod
  def Args(parser):
    pass

  @staticmethod
  def AddDefaultArgs(parser):
    parser.add_argument('--debug', action='store_true',
                        help='Output debug logging.')

  @staticmethod
  def AddProductArgs(parser, targeted=True):
    parser.add_argument('--specification', default=util.FindProjectSpec(),
                        help='The project specification file to read from. '
                        '(default {} in current or parent dirs)'.format(
                          util.PROJECT_SPEC_FILENAME))
    if targeted:
      parser.add_argument('--target', help='The target to build the image of.')

  @classmethod
  def set_group(cls, grp):
    cls._group = grp

  @classmethod
  def set_parser(cls, parser):
    cls.parser = parser

  @classmethod
  def group(cls):
    try:
      return cls._group
    except AttributeError:
      return None

  def __init__(self):
    self._timer = timer.Timer(type(self).__name__)

  def ValidateTarget(self, target, os=True, os_downloaded=True,
                     board=True, board_downloaded=True):
    """Confirm that a target specifies valid board and os.

    If validating both os and board, also confirms that the two are
    compatible.

    Args:
      target: The target to validate.
      os: If True, validate that the desired os exists.
      os_downloaded: If True, validate that the desired os is downloaded.
        Ignored if os = False.
      board: If True, validate that the desired board exists.
      board_downloaded: If True, validate that the desired board is downloaded.
        Ignored if board = False.

    Raises:
      ValidationError: if a required OS or Board version is not installed.
    """
    validation_message_start = '{}: Invalid target "{}": '.format(
      target.origin, target.name)
    if os:
      if target.os != 'brillo':
        raise ValidationError(validation_message_start +
                              'The BDK only supports "brillo" '
                              'as an operating system '
                              '(requested "{}").'.format(
                                target.os))
      if os_downloaded and target.os_version != util.GetOSVersion():
        # TODO(b/27677026): Validate download status once OSes are
        #   downloaded like BSPs. Throw NotDownloadedError.
        raise ValidationError(validation_message_start +
                              'This version of the BDK only supports '
                              'Brillo version {} (requested {}).'.format(
                                util.GetOSVersion(), target.os_version))
    if board:
      bsp_manifest = manifest.Manifest.FromJson(
        os_path=util.DEPRECATED_GetDefaultOSPath())
      if not target.board in bsp_manifest.devices:
        raise ValidationError(validation_message_start +
                              'Unrecognized board name: "{}". Run '
                              '`bdk bsp list` to see available boards'.format(
                                target.board))
      device = bsp_manifest.devices[target.board]
      if target.board_version != device.version:
        raise ValidationError(validation_message_start +
                              '{} is the only supported version for board '
                              '"{}" (requested {})'.format(
                                device.version, target.board,
                                target.board_version))
      if board_downloaded and not bsp_manifest.IsBspAvailable(target.board):
        raise NotDownloadedError(validation_message_start +
                                 'Support package for "{0}" is not downloaded. '
                                 'Run `bdk bsp download {0}`.'.format(
                                   target.board))

    if os and board:
      # TODO(b/27654613): Check for compatibility.
      compatible = True
      if not compatible:
        raise CompatibilityError('Requested OS version {} and board "{}.{}", '
                                 'which are not compatible.'.format(
                                   target.os_version, target.board,
                                   target.board_version))

  def GetSpecAndTarget(self, args, **kwargs):
    """Creates and verifies the spec and target to use.

    Args:
      args: parsed arg namespace; spec and target are based on
          args.specification and args.target.
      kwargs: args to pass to ValidateTarget().

    Returns:
      A tuple of (ProjectSpec, Target) objects.

    Raises:
      On failure, raises the appropriate subclass of Error.
    """
    if not args.specification:
      raise SpecError('No project spec could be found. Either run from a '
                      'directory containing a project spec named "{}" '
                      '(or run from within a subdirectory thereof), '
                      'or specify a project spec file with '
                      '`--specification`'.format(util.PROJECT_SPEC_FILENAME))
    try:
      spec = project_spec.ProjectSpec.from_xml(args.specification)
    except (IOError, common.LoadError) as error:
      raise SpecError('Error parsing product spec {}: {}'.format(
          args.specification, error))

    try:
      target = spec.get_target(args.target)
    except KeyError as error:
      raise TargetError(str(error))

    self.ValidateTarget(target, **kwargs)

    return (spec, target)

  def SetMetricsClass(self, class_name):
    """Only necessary if you want to override the default metrics class.

    By default the class will be the command's class name.
    """
    self._timer.name = class_name

  def SetMetricsLabel(self, label):
    """Add an optional label to the metrics being sent by this command."""
    self._timer.label = label

  def RunWithMetrics(self, args):
    """Wraps Run() with metrics collection and upload.

    This function times the call to Run(), and after completion
    uploads metrics (if the user has opted in) containing the
    command and timing data.

    Currently we upload metrics for all cases except KeyboardInterrupt,
    in order to make Ctrl+C as responsive as possible. If we get async
    metrics uploads going, it would probably be helpful to upload those
    as well (http://b/27703295).

    Args:
      args: list of args to pass to Run().

    Returns:
      Run() return value, or GENERIC_ERROR on uncaught exception.

    Raises:
      Passes up any exceptions thrown by Run().
    """
    result = None
    try:
      self._timer.Start()
      result = self.Run(args)
    except KeyboardInterrupt:
      # Leave result as None to skip metrics upload for Ctrl+C.
      raise
    except:
      result = GENERIC_ERROR
      raise
    finally:
      if result is not None:
        self._timer.Stop()
        metrics_util.send_hit_and_retries(
            timing.Timing.FromTimer(self._timer, result))

    return result

  def Run(self, args):
    """Called when the command is used.

    Returns:
      0 if successful, an exit code otherwise.
    """
    raise NotImplementedError('Run() must be overridden')


class Group(object):

  @staticmethod
  def GroupArgs(parser):
    """Set args that are available for all commands in a group."""
    pass
