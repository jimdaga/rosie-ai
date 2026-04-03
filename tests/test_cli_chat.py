"""Tests for chat REPL CLI command."""
import pytest
from unittest.mock import MagicMock, patch, call
from argparse import Namespace


@pytest.fixture
def mock_vector_store_instance():
    """Mock VectorStore instance."""
    mock = MagicMock()
    mock.count.return_value = 10  # Non-empty knowledge base by default
    return mock


@pytest.fixture
def mock_engine_instance():
    """Mock QueryEngine instance."""
    mock = MagicMock()
    mock.query.return_value = iter(["Test response"])
    return mock


def test_chat_repl_basic(capsys, mock_vector_store_instance, mock_engine_instance):
    """Test basic REPL flow with a question and exit."""
    from local_agent.cli import cmd_chat

    # Mock dependencies
    with patch('local_agent.cli.VectorStore', return_value=mock_vector_store_instance), \
         patch('local_agent.cli.QueryEngine', return_value=mock_engine_instance), \
         patch('local_agent.cli.Console') as mock_console_class:

        mock_console = MagicMock()
        mock_console_class.return_value = mock_console

        # Mock input to ask a question then exit
        def mock_input_fn(prompt):
            if not hasattr(mock_input_fn, 'call_count'):
                mock_input_fn.call_count = 0
            mock_input_fn.call_count += 1

            if mock_input_fn.call_count == 1:
                return "What is Bob working on?"
            else:
                return "exit"

        args = Namespace()
        cmd_chat(args, input_fn=mock_input_fn)

        # Verify QueryEngine.query was called with the question
        mock_engine_instance.query.assert_called_once_with("What is Bob working on?")

        # Verify response header was printed
        assert any('[bold steel_blue1]Rosie:[/bold steel_blue1]' in str(call_args)
                   for call_args in mock_console.print.call_args_list)

        # Verify goodbye message was printed
        assert any('[dim]Goodbye.[/dim]' in str(call_args)
                   for call_args in mock_console.print.call_args_list)


def test_chat_exit_quit(capsys, mock_vector_store_instance, mock_engine_instance):
    """Test that 'quit' exits cleanly."""
    from local_agent.cli import cmd_chat

    with patch('local_agent.cli.VectorStore', return_value=mock_vector_store_instance), \
         patch('local_agent.cli.QueryEngine', return_value=mock_engine_instance), \
         patch('local_agent.cli.Console') as mock_console_class:

        mock_console = MagicMock()
        mock_console_class.return_value = mock_console

        def mock_input_fn(prompt):
            return "quit"

        args = Namespace()
        cmd_chat(args, input_fn=mock_input_fn)

        # Verify QueryEngine.query was NOT called
        mock_engine_instance.query.assert_not_called()

        # Verify goodbye message was printed
        assert any('[dim]Goodbye.[/dim]' in str(call_args)
                   for call_args in mock_console.print.call_args_list)


def test_chat_empty_input(capsys, mock_vector_store_instance, mock_engine_instance):
    """Test that empty input is skipped without calling engine.query."""
    from local_agent.cli import cmd_chat

    with patch('local_agent.cli.VectorStore', return_value=mock_vector_store_instance), \
         patch('local_agent.cli.QueryEngine', return_value=mock_engine_instance), \
         patch('local_agent.cli.Console') as mock_console_class:

        mock_console = MagicMock()
        mock_console_class.return_value = mock_console

        def mock_input_fn(prompt):
            if not hasattr(mock_input_fn, 'call_count'):
                mock_input_fn.call_count = 0
            mock_input_fn.call_count += 1

            if mock_input_fn.call_count == 1:
                return ""  # Empty input
            else:
                return "exit"

        args = Namespace()
        cmd_chat(args, input_fn=mock_input_fn)

        # Verify QueryEngine.query was NOT called (empty input skipped)
        mock_engine_instance.query.assert_not_called()


def test_chat_keyboard_interrupt(capsys, mock_vector_store_instance, mock_engine_instance):
    """Test that Ctrl+C (KeyboardInterrupt) exits gracefully."""
    from local_agent.cli import cmd_chat

    with patch('local_agent.cli.VectorStore', return_value=mock_vector_store_instance), \
         patch('local_agent.cli.QueryEngine', return_value=mock_engine_instance), \
         patch('local_agent.cli.Console') as mock_console_class:

        mock_console = MagicMock()
        mock_console_class.return_value = mock_console

        def mock_input_fn(prompt):
            raise KeyboardInterrupt()

        args = Namespace()
        cmd_chat(args, input_fn=mock_input_fn)

        # Verify goodbye message was printed with newline prefix
        printed_calls = [str(call_args) for call_args in mock_console.print.call_args_list]
        # Look for the goodbye message - it may be in a single call or separate calls
        goodbye_found = any('[dim]Goodbye.[/dim]' in call_str for call_str in printed_calls)
        assert goodbye_found, f"Expected goodbye message in: {printed_calls}"


def test_chat_api_error(capsys, mock_vector_store_instance, mock_engine_instance):
    """Test that API errors are displayed in red and REPL continues."""
    from local_agent.cli import cmd_chat

    # Make engine.query raise an exception
    mock_engine_instance.query.side_effect = Exception("API connection failed")

    with patch('local_agent.cli.VectorStore', return_value=mock_vector_store_instance), \
         patch('local_agent.cli.QueryEngine', return_value=mock_engine_instance), \
         patch('local_agent.cli.Console') as mock_console_class:

        mock_console = MagicMock()
        mock_console_class.return_value = mock_console

        def mock_input_fn(prompt):
            if not hasattr(mock_input_fn, 'call_count'):
                mock_input_fn.call_count = 0
            mock_input_fn.call_count += 1

            if mock_input_fn.call_count == 1:
                return "What is happening?"  # Will trigger error
            else:
                return "exit"

        args = Namespace()
        cmd_chat(args, input_fn=mock_input_fn)

        # Verify error message was printed in red
        printed_calls = [str(call_args) for call_args in mock_console.print.call_args_list]
        error_found = any('[red]' in call_str and 'API connection failed' in call_str
                          for call_str in printed_calls)
        assert error_found, f"Expected red error message in: {printed_calls}"


def test_chat_empty_knowledge_base(capsys):
    """Test that empty knowledge base prints warning and exits."""
    from local_agent.cli import cmd_chat

    mock_vector_store_instance = MagicMock()
    mock_vector_store_instance.count.return_value = 0  # Empty knowledge base

    with patch('local_agent.cli.VectorStore', return_value=mock_vector_store_instance), \
         patch('local_agent.cli.Console') as mock_console_class:

        mock_console = MagicMock()
        mock_console_class.return_value = mock_console

        args = Namespace()
        cmd_chat(args, input_fn=lambda prompt: "this should not be called")

        # Verify warning message was printed
        printed_calls = [str(call_args) for call_args in mock_console.print.call_args_list]
        warning_found = any('No indexed data found' in call_str and 'local-agent index' in call_str
                            for call_str in printed_calls)
        assert warning_found, f"Expected warning message in: {printed_calls}"
