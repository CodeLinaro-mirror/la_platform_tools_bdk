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


"""Unit tests for climanager.py."""


import os
import unittest

import bdk
from cli import clicommand
from cli import climanager
from core import util_stub
from test import stubs


# The test_cli package contains the necessary file structure to instantiate a
# Cli object with a few commands. See the test_cli package for test command
# implementation.
TEST_COMMAND_PACKAGE = os.path.join(os.path.dirname(__file__), 'test_cli')


class ParsingTest(unittest.TestCase):
  """Provides some common parse checking functionality."""

  # Each test must provide the command name and a cli object to parse.
  command = None
  cli = None

  # Test can provide a set of default kwargs to use if unspecified.
  defaults = {}

  def check_parse(self, input_args, **kwargs):
    """Parses args and verifies they match kwargs.

    Also checks that self.command matches the name of the CliCommand
    class that was selected.

    This may be called multiple times from a single test, it doesn't
    change any state.

    Args:
      input_args: list of string arguments to the parser.
      **kwargs: expected parsed namespace.

    Raises:
      On failure, raises unittest exceptions.
    """
    parsed = vars(self.cli._ParseArgs(input_args))

    # command_type is used internally, make sure it's the correct class.
    self.assertEqual(self.command,
                     parsed.pop('command_type').__name__.lower())

    for k, v in self.defaults.iteritems():
      kwargs.setdefault(k, v)
    self.assertDictEqual(kwargs, parsed)


class FakeCliTest(ParsingTest):
  """Tests argument parsing using our test CLI."""

  def setUp(self):
    self.cli = climanager.Cli('climanager_unittest_cli', TEST_COMMAND_PACKAGE)

  def check_parse(self, input_args, **kwargs):
    """Overrides check_parse() to add some helper functionality.

    For convenience, this override automatically prepends self.command
    so it doesn't have to be repeatedly specified in tests. It also runs
    the checker both with and without the --debug flag, unless debug
    was explicitly given in kwargs.

    These conveniences only work for the simple fake CLI with no
    subparsers, otherwise it becomes too complicated and error-prone
    to try to find the correct command and where to put --debug.

    Args:
      input_args: list of string arguments to the parser.
      **kwargs: expected parsed namespace.
    """
    check_func = super(FakeCliTest, self).check_parse
    if 'debug' in kwargs:
      check_func([self.command] + input_args, **kwargs)
    else:
      check_func([self.command] + input_args, debug=False, **kwargs)
      check_func([self.command, '--debug'] + input_args, debug=True, **kwargs)


class PositionalOptionalTest(FakeCliTest):
  """Tests parsing the PositionalOptional command."""

  command = 'positionaloptional'

  def test_positional(self):
    self.check_parse(['foo'], positional='foo', optional=None)

  def test_both(self):
    for args in (['foo', '--optional', 'bar'],
                 ['--optional', 'bar', 'foo']):
      self.check_parse(args, positional='foo', optional='bar')

  def test_invalid(self):
    for args in ([],
                 ['foo', 'unknown_positional'],
                 ['foo', '--unknown_option']):
      with self.assertRaises(SystemExit):
        self.cli._ParseArgs(args)


class RemainderTest(FakeCliTest):
  """Tests parsing the Remainder command."""

  command = 'remainder'

  def test_empty(self):
    for args in ([],
                 ['--']):
      self.check_parse(args, remainder=[])

  def test_multiple_separators(self):
    """Tests that only the first '--' is removed."""
    self.check_parse(['--', '--'], remainder=['--'])
    self.check_parse(['--', 'foo', '--'], remainder=['foo', '--'])

  def test_remainder(self):
    for args in (['foo'],
                 ['--bar'],
                 ['foo', '--bar'],
                 ['--bar', 'foo']):
      self.check_parse(args, remainder=args)
      self.check_parse(['--'] + args, remainder=args)

  def test_optional_overlap(self):
    """Tests parsing optional overlap in remainder."""
    # If an optional could match either the command or the remainder, it goes
    # to the command unless '--' is used to separate.
    self.check_parse(['--', '--debug'], remainder=['--debug'])

    # Once a remainder arg is found, the rest of the args are assumed to be
    # remainder even if they overlap with explicit options.
    for args in (['foo', '--debug'],
                 ['foo', '--debug', '--debug'],
                 ['--bar', '--debug'],
                 ['--bar', '--debug', '--debug']):
      self.check_parse(args, remainder=args)


class PositionalRemainderTest(FakeCliTest):
  """Tests parsing the PositionalRemainder command."""

  command = 'positionalremainder'

  def test_base(self):
    self.check_parse(['foo'], positional='foo', remainder=[])
    self.check_parse(['foo', 'bar'], positional='foo', remainder=['bar'])
    self.check_parse(['foo', '--baz'], positional='foo', remainder=['--baz'])

  def test_invalid(self):
    for args in ([],
                 ['--bar'],
                 ['--bar', 'foo']):
      with self.assertRaises(SystemExit):
        self.check_parse(args)


class OptionalsRemainderTest(FakeCliTest):
  """Tests parsing the OptionalsRemainder command."""

  command = 'optionalsremainder'

  def test_base(self):
    self.check_parse(['foo'], flag_a=False, flag_b=False, option_x=None,
                     remainder=['foo'])

  def test_short_options(self):
    """Tests a few different ways to give short options."""
    for args in (['-a', '-b', '-x', 'X', 'foo'],
                 ['-ab', '-x=X', 'foo'],
                 ['-abxX', 'foo']):
      self.check_parse(args, flag_a=True, flag_b=True, option_x='X',
                       remainder=['foo'])

  def test_optional_overlap(self):
    """Tests that overlapping options stay in the remainder."""
    remainder = ['-b', '-x', 'Y', '-xZ', '-q']

    self.check_parse(['-abxX', '--'] + remainder,
                     flag_a=True, flag_b=True, option_x='X',
                     remainder=remainder)
    self.check_parse(['-abxX', 'foo'] + remainder,
                     flag_a=True, flag_b=True, option_x='X',
                     remainder=['foo'] + remainder)
    self.check_parse(['-abxX', '--bar'] + remainder,
                     flag_a=True, flag_b=True, option_x='X',
                     remainder=['--bar'] + remainder)


class BdkTest(ParsingTest):
  """Tests for the actual BDK CLI.

  These tests should only verify argument parsing, and should be
  kept somewhat minimal to avoid problems keeping them in sync with
  the CLI. Actual behavior/logic tests for the CLI should live next
  to the implementation instead.
  """

  _PROJECT_SPEC = 'bdk_test_project_spec.xml'

  defaults = {
      'debug': False,
      'specification': _PROJECT_SPEC,
      'target': None
  }

  def setUp(self):
    # Set BDK_V2_DEVELOPMENT environment var to enable the V2 commands.
    self.stub_os = stubs.StubOs()
    self.stub_os.environ['BDK_V2_DEVELOPMENT'] = 'true'

    self.stub_util = util_stub.StubUtil()
    self.stub_util.project_spec = self._PROJECT_SPEC

    clicommand.util = self.stub_util

    bdk.os = self.stub_os
    self.cli = bdk.GetBdkCli()


class BdkAdbTest(BdkTest):
  """Tests bdk adb parsing."""

  command = 'adb'

  def test_base(self):
    for passthrough in ([],
                        ['devices'],
                        ['-s', 'foo', 'shell']):
      self.check_parse(['root', 'adb'] + passthrough, args=passthrough)

  def test_debug(self):
    """Tests when --debug applies to the bdk and when it's passed through."""
    self.check_parse(['root', 'adb', '--debug'], debug=True, args=[])
    self.check_parse(['root', 'adb', '--', '--debug'], args=['--debug'])
    self.check_parse(['root', 'adb', 'shell', '--debug'],
                     args=['shell', '--debug'])

    # --debug is currently an option of the final leaf commands, so trying
    # to specify it earlier is an error.
    with self.assertRaises(SystemExit):
      self.check_parse(['--debug', 'root', 'adb'])
    with self.assertRaises(SystemExit):
      self.check_parse(['root', '--debug', 'adb'])
