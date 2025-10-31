"""
Base test class for claude-code-wrapper tests.

This module provides common test utilities and base classes that replace
the pytest fixtures previously defined in conftest.py.
"""

import unittest
import tempfile
import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch
from omegaconf import OmegaConf
import yaml


class BaseTestCase(unittest.TestCase):
    """Base test class with common utilities for all tests."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary directory
        self.temp_dir = tempfile.mkdtemp()
        
        # Create mock configuration
        self.mock_config = self._create_mock_config()
        
        # Create mock context
        self.mock_context = self._create_mock_context()
        
        # Patch OmegaConf.load to return mock config
        self.omega_patcher = patch('omegaconf.OmegaConf.load', return_value=self.mock_config)
        self.omega_patcher.start()
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Stop the patcher
        self.omega_patcher.stop()
        
        # Remove temporary directory
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_mock_config(self):
        """Create a mock configuration for testing."""
        return OmegaConf.create({
            'project_root': './',
            'path': {
                'tech_stack': './dev/tech-stack.md',
                'artifact_path': 'com/example/bddworkshop',
                'app_path': 'src/main/java',
                'app_package': './src/main/java/com/example/bddworkshop',
                'test_path': 'src/test/java',
                'test_package': './src/test/java/com/example/bddworkshop',
                'stepDef_package': './src/test/java/com/example/bddworkshop/stepdefs',
                'stepDef_package_namespace': 'com.example.bddworkshop.stepdefs',
                'test_resource_package': './src/test/resources',
                'analysis_package': './analysis',
                'api_spec': './api.yml'
            }
        })
    
    def _create_mock_context(self):
        """Create a mock context object for testing."""
        context = MagicMock()
        context.resolved_cfg = self.mock_config
        return context
    
    def create_sample_feature_file(self, filename='test.feature'):
        """Create a sample feature file for testing."""
        feature_content = """Feature: Test Feature
  This is a test feature for unit testing

  Scenario: First test scenario
    Given I have a test condition
    When I perform a test action
    Then I should see a test result

  Scenario: Second test scenario
    Given I have another test condition
    When I perform another test action
    Then I should see another test result
"""
        
        feature_file = os.path.join(self.temp_dir, filename)
        with open(feature_file, 'w', encoding='utf-8') as f:
            f.write(feature_content)
        
        return feature_file
    
    def create_sample_api_spec(self, filename='api.yml'):
        """Create a sample OpenAPI specification file for testing."""
        api_content = {
            'openapi': '3.0.3',
            'info': {
                'title': 'Test API',
                'version': '1.0.0'
            },
            'paths': {
                '/test': {
                    'post': {
                        'summary': 'a test operation',
                        'requestBody': {
                            'required': True,
                            'content': {
                                'application/json': {
                                    'schema': {
                                        'type': 'object',
                                        'required': ['testField'],
                                        'properties': {
                                            'testField': {
                                                'type': 'string'
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        'responses': {
                            '200': {
                                'description': 'Success'
                            }
                        }
                    }
                }
            }
        }
        
        api_file = os.path.join(self.temp_dir, filename)
        with open(api_file, 'w', encoding='utf-8') as f:
            yaml.dump(api_content, f)
        
        return api_file
    
    def create_mock_java_template_dir(self):
        """Create a mock Java template directory for testing."""
        template_dir = os.path.join(self.temp_dir, 'templates')
        os.makedirs(template_dir, exist_ok=True)
        
        # Create a simple template file
        template_content = """package {{ package }};

public class {{ class_name }} {
    // Template for {{ step_template }}
}
"""
        
        template_file = os.path.join(template_dir, 'stepclass.java.j2')
        with open(template_file, 'w', encoding='utf-8') as f:
            f.write(template_content)
        
        return template_dir
    
    def get_sample_gherkin_scenarios(self):
        """Provide sample gherkin scenarios for testing."""
        return [
            {
                'name': 'Test scenario 1',
                'steps': [
                    {'keyword': 'Given ', 'text': 'I have a test condition', 'keywordType': 'Context'},
                    {'keyword': 'When ', 'text': 'I perform a test action', 'keywordType': 'Action'},
                    {'keyword': 'Then ', 'text': 'I should see a test result', 'keywordType': 'Outcome'}
                ]
            },
            {
                'name': 'Test scenario 2',
                'steps': [
                    {'keyword': 'Given ', 'text': 'I have another test condition', 'keywordType': 'Context'},
                    {'keyword': 'When ', 'text': 'I perform another test action', 'keywordType': 'Action'},
                    {'keyword': 'Then ', 'text': 'I should see another test result', 'keywordType': 'Outcome'}
                ]
            }
        ]


class IntegrationTestCase(BaseTestCase):
    """Base test class for integration tests."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        super().setUp()
        # Additional setup for integration tests if needed
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        # Additional cleanup for integration tests if needed
        super().tearDown()


class CaptureStdout:
    """Context manager to capture stdout for testing CLI output."""
    
    def __init__(self):
        import sys
        from io import StringIO
        self.old_stdout = sys.stdout
        self.captured_output = StringIO()
    
    def __enter__(self):
        import sys
        sys.stdout = self.captured_output
        return self.captured_output
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import sys
        sys.stdout = self.old_stdout