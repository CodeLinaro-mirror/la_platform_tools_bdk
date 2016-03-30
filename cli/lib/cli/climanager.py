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

"""BDK CLI management."""


import argparse

from cli import clicommand
from cli import importutils
import error


class Error(error.Error):
  """Raised when CommandGroup directories and files don't match expectations."""


class CommandGroup(object):
  """A CLI Command Group."""

  def __init__(self, name, path, parent=None):
    self.name = name
    self.parent = parent
    self.path = path
    self.group_class = self.GetGroupClassType()

    if parent is None:
      self.parser = argparse.ArgumentParser(
          prog=name, description=self.group_class.__doc__)
    else:
      self.parser = parent.subparsers.add_parser(
          name, help=self.group_class.__doc__)
    self.subparsers = self.parser.add_subparsers()

    self.FindCommands()

  def AddCommandGroup(self, name, path):
    CommandGroup(name, path, parent=self)

  def AddCommand(self, command_type):
    name = command_type.__name__.lower()
    help_string = command_type.__doc__
    com_parser = self.subparsers.add_parser(name, description=help_string,
                                            help=help_string)
    com_parser.set_defaults(command_type=command_type)

    # Add arguments to the parser. If REMAINDER is used, it must come last.
    command_type.AddDefaultArgs(com_parser)
    command_type.Args(com_parser)
    self.group_class.GroupArgs(com_parser)
    if command_type.remainder_arg:
      com_parser.add_argument(command_type.remainder_arg[0],
                              nargs=argparse.REMAINDER,
                              help=command_type.remainder_arg[1])

    # Update the command with its parentage.
    command_type.set_group(self)

  def FindTypes(self, module, find_type):
    class_types = []
    for item in module.__dict__.values():
      if issubclass(type(item), type):
        if issubclass(item, find_type):
          class_types.append(item)
    return class_types

  def FindCommands(self):
    count = 0
    # Iterate modules looking for commands.
    for module in importutils.ModuleIter(self.path):
      class_types = self.FindTypes(module, clicommand.Command)
      for class_type in class_types:
        self.AddCommand(class_type)
        count += 1
    if count == 0:
      # TODO(b/25951591): Change to use metric reporting Exception.
      raise Error('No commands in command group {}'.format(self.name))

  def GetGroupClassType(self):
    package = importutils.LoadPackage(self.path)
    class_types = self.FindTypes(package, clicommand.Group)
    if len(class_types) != 1:
      # TODO(b/25951591): Change to use metric reporting Exceptions.
      raise Error('Expected exactly 1 class type for group {}. Found {}'.format(
          self.name, class_types))
    return class_types[0]


class Cli(object):
  """CLI management.

  Attributes:
    args: the parsed arg namespace (after Execute() has been run).
  """

  def __init__(self, name, root_path):
    """Initializes the Cli object.

    Args:
      name: top-level CLI name.
      root_path: path to the package containing top-level commands.
    """
    self.name = name
    self.root_path = root_path
    self.root_group = CommandGroup(name, root_path)
    self.args = None

  def AddCommandGroup(self, name, path):
    """Adds a command group to the CLI.

    Args:
      name: command name.
      path: path to the package containing the grouped subcommands.
    """
    self.root_group.AddCommandGroup(name, path)

  def _ParseArgs(self, args=None):
    """Parses the commandline.

    Args:
      args: list of string args to parse, or None to use sys.argv.

    Returns:
      The parsed argument namespace.
    """
    # TODO(dpursell, http://b/27795688): try switching to parse_known_args(),
    # then if args.command_type.remainder_arg is set, do whatever trickery is
    # needed to patch the failure cases.
    args = self.root_group.parser.parse_args(args)
    return args

  def Execute(self, args=None):
    """Runs the selected command.

    Args:
      args: list of string args to parse, or None to use sys.argv.

    Returns:
      The result of the selected command's Run() function.

    Raises:
      TypeError: command Run() function returned a non-integer value.
    """
    self.args = self._ParseArgs(args)
    command = self.args.command_type()
    result = command.RunWithMetrics(self.args)

    # Enforce the return type with a useful message.
    if not isinstance(result, int):
      raise TypeError('Non-integer return code from "{0} {1}". '
                      'Please report this bug!'.format(
                          self.args.command_type.group().name,
                          self.args.command_type.__name__.lower()))
    return result
