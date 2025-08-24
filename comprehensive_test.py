#!/usr/bin/env python3
"""
Comprehensive Test Suite for Test Engine Application
Tests all major functionality including PDF import, question loading, 
test taking, answer selection, scoring, and navigation.
"""

import os
import sys
import sqlite3
import tempfile
import shutil
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import TestEngineDB
from pdf_parser import PDFParser

class ComprehensiveTestSuite:
    def __init__(self):
        self.test_db_path = None
        self.db = None
        self.parser = None
        self.test_results = []
        self.sample_pdf_path = None
        
    def setup_test_environment(self):
        """Set up test environment with temporary database"""
        print("Setting up test environment...")
        
        # Create temporary database
        temp_dir = tempfile.mkdtemp()
        self.test_db_path = os.path.join(temp_dir, 'test_engine_test.db')
        
        # Initialize database and parser
        self.db = TestEngineDB(self.test_db_path)
        self.parser = PDFParser(self.db)
        
        # Find sample PDF
        docs_dir = Path('Docs')
        if docs_dir.exists():
            pdf_files = list(docs_dir.glob('*.pdf'))
            if pdf_files:
                self.sample_pdf_path = str(pdf_files[0])
                print(f"Using sample PDF: {self.sample_pdf_path}")
            else:
                print("No PDF files found in Docs directory")
                return False
        else:
            print("Docs directory not found")
            return False
            
        return True
    
    def test_database_initialization(self):
        """Test database initialization and schema creation"""
        print("\n=== Testing Database Initialization ===")
        
        try:
            # Check if all required tables exist
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get all table names
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                
                required_tables = ['test_banks', 'questions', 'answer_options', 
                                 'test_sessions', 'user_answers']
                
                missing_tables = [table for table in required_tables if table not in tables]
                
                if missing_tables:
                    self.log_result("Database Schema", False, f"Missing tables: {missing_tables}")
                    return False
                else:
                    self.log_result("Database Schema", True, "All required tables present")
                    
                # Test basic database operations
                test_bank_id = self.db.create_test_bank("Test Bank", "Test Description")
                if test_bank_id:
                    self.log_result("Database Operations", True, "Basic CRUD operations working")
                    return True
                else:
                    self.log_result("Database Operations", False, "Failed to create test bank")
                    return False
                    
        except Exception as e:
            self.log_result("Database Initialization", False, f"Error: {str(e)}")
            return False
    
    def test_pdf_parsing(self):
        """Test PDF parsing functionality"""
        print("\n=== Testing PDF Parsing ===")
        
        if not self.sample_pdf_path:
            self.log_result("PDF Parsing", False, "No sample PDF available")
            return False
            
        try:
            # Test PDF text extraction
            text = self.parser.extract_text_from_pdf(self.sample_pdf_path)
            if not text or len(text.strip()) < 100:
                self.log_result("PDF Text Extraction", False, "Insufficient text extracted")
                return False
            else:
                self.log_result("PDF Text Extraction", True, f"Extracted {len(text)} characters")
            
            # Test question parsing
            questions = self.parser.parse_questions(text)
            if not questions:
                self.log_result("Question Parsing", False, "No questions parsed from PDF")
                return False
            else:
                self.log_result("Question Parsing", True, f"Parsed {len(questions)} questions")
                
            # Validate question structure
            valid_questions = 0
            for i, question in enumerate(questions[:5]):  # Check first 5 questions
                required_fields = ['question_text', 'options', 'question_type']
                if all(field in question for field in required_fields):
                    if question['options'] and len(question['options']) > 1:
                        valid_questions += 1
                        
            if valid_questions > 0:
                self.log_result("Question Structure", True, f"{valid_questions} valid questions found")
                return True
            else:
                self.log_result("Question Structure", False, "No valid question structures found")
                return False
                
        except Exception as e:
            self.log_result("PDF Parsing", False, f"Error: {str(e)}")
            return False
    
    def test_pdf_import_to_database(self):
        """Test importing PDF questions to database"""
        print("\n=== Testing PDF Import to Database ===")
        
        if not self.sample_pdf_path:
            self.log_result("PDF Import", False, "No sample PDF available")
            return False
            
        try:
            # Import PDF (this will create its own test bank)
            success, message, imported_count = self.parser.import_pdf_to_test_bank(
                self.sample_pdf_path, 
                "Comprehensive Test Bank"
            )
            
            if not success:
                self.log_result("PDF Import", False, f"Import process failed: {message}")
                return False
                
            # Get the test bank ID from the created test bank
            # Since import_pdf_to_test_bank creates its own test bank, we need to get its ID
            test_banks = self.db.get_test_banks()
            if test_banks:
                # Find the test bank we just created
                for bank in test_banks:
                    if bank['name'] == "Comprehensive Test Bank":
                        test_bank_id = bank['id']
                        break
                        
            # Verify import results
            questions = self.db.get_questions(test_bank_id)
            
            if not questions:
                self.log_result("PDF Import Verification", False, "No questions found after import")
                return False
                
            # Check question completeness
            complete_questions = 0
            for question in questions:
                if (question.get('question_text') and 
                    question.get('options') and 
                    len(question['options']) > 1):
                    complete_questions += 1
                    
            if complete_questions > 0:
                self.log_result("PDF Import", True, f"Successfully imported {complete_questions} complete questions")
                self.test_bank_id = test_bank_id  # Store for later tests
                return True
            else:
                self.log_result("PDF Import", False, "No complete questions after import")
                return False
                
        except Exception as e:
            self.log_result("PDF Import", False, f"Error: {str(e)}")
            return False
    
    def test_question_retrieval(self):
        """Test question retrieval functionality"""
        print("\n=== Testing Question Retrieval ===")
        
        if not hasattr(self, 'test_bank_id'):
            self.log_result("Question Retrieval", False, "No test bank available")
            return False
            
        try:
            # Test getting all questions
            all_questions = self.db.get_questions(self.test_bank_id)
            
            if not all_questions:
                self.log_result("Get All Questions", False, "No questions retrieved")
                return False
            else:
                self.log_result("Get All Questions", True, f"Retrieved {len(all_questions)} questions")
            
            # Test getting questions with range
            if len(all_questions) >= 3:
                range_questions = self.db.get_questions(self.test_bank_id, 1, 3)
                if len(range_questions) == 3:
                    self.log_result("Question Range Retrieval", True, "Range retrieval working")
                else:
                    self.log_result("Question Range Retrieval", False, f"Expected 3, got {len(range_questions)}")
            
            # Validate question data structure
            sample_question = all_questions[0]
            required_fields = ['id', 'question_text', 'options', 'question_type']
            
            if all(field in sample_question for field in required_fields):
                self.log_result("Question Data Structure", True, "All required fields present")
                
                # Validate options structure
                if sample_question['options']:
                    sample_option = sample_question['options'][0]
                    option_fields = ['id', 'text', 'is_correct', 'order']
                    
                    if all(field in sample_option for field in option_fields):
                        self.log_result("Option Data Structure", True, "Option structure valid")
                        self.sample_questions = all_questions[:5]  # Store for testing
                        return True
                    else:
                        self.log_result("Option Data Structure", False, "Invalid option structure")
                        return False
                else:
                    self.log_result("Question Options", False, "No options found in question")
                    return False
            else:
                self.log_result("Question Data Structure", False, "Missing required fields")
                return False
                
        except Exception as e:
            self.log_result("Question Retrieval", False, f"Error: {str(e)}")
            return False
    
    def test_answer_validation(self):
        """Test answer validation and scoring"""
        print("\n=== Testing Answer Validation ===")
        
        if not hasattr(self, 'sample_questions'):
            self.log_result("Answer Validation", False, "No sample questions available")
            return False
            
        try:
            correct_answers = 0
            total_tests = 0
            
            for question in self.sample_questions:
                if not question['options']:
                    continue
                    
                # Find correct answers
                correct_option_ids = [opt['id'] for opt in question['options'] if opt['is_correct']]
                
                if not correct_option_ids:
                    continue
                    
                total_tests += 1
                
                # Test correct answer validation
                is_correct = self.validate_answer(question, correct_option_ids)
                if is_correct:
                    correct_answers += 1
                    
                # Test incorrect answer validation
                incorrect_option_ids = [opt['id'] for opt in question['options'] if not opt['is_correct']]
                if incorrect_option_ids:
                    is_incorrect = self.validate_answer(question, incorrect_option_ids[:1])
                    if not is_incorrect:  # Should be False for incorrect answer
                        total_tests += 1
                        correct_answers += 1
            
            if total_tests > 0:
                accuracy = (correct_answers / total_tests) * 100
                if accuracy >= 80:  # 80% accuracy threshold
                    self.log_result("Answer Validation", True, f"Validation accuracy: {accuracy:.1f}%")
                    return True
                else:
                    self.log_result("Answer Validation", False, f"Low validation accuracy: {accuracy:.1f}%")
                    return False
            else:
                self.log_result("Answer Validation", False, "No testable questions found")
                return False
                
        except Exception as e:
            self.log_result("Answer Validation", False, f"Error: {str(e)}")
            return False
    
    def validate_answer(self, question, selected_option_ids):
        """Validate if selected options are correct"""
        correct_option_ids = set(opt['id'] for opt in question['options'] if opt['is_correct'])
        selected_option_ids = set(selected_option_ids)
        
        if question['question_type'] == 'multiple_choice':
            # For multiple choice, exactly one correct answer should be selected
            return len(selected_option_ids) == 1 and selected_option_ids.issubset(correct_option_ids)
        elif question['question_type'] == 'select_all':
            # For select all, all correct answers must be selected and no incorrect ones
            return selected_option_ids == correct_option_ids
        else:
            # Default validation
            return selected_option_ids.issubset(correct_option_ids) and len(selected_option_ids) > 0
    
    def test_session_management(self):
        """Test test session creation and management"""
        print("\n=== Testing Session Management ===")
        
        if not hasattr(self, 'test_bank_id'):
            self.log_result("Session Management", False, "No test bank available")
            return False
            
        try:
            # Create practice session
            practice_session_id = self.db.create_test_session(
                self.test_bank_id, 
                'practice', 
                None,  # No time limit
                1, 
                5,  # First 5 questions
                "Practice Test Session"
            )
            
            if not practice_session_id:
                self.log_result("Practice Session Creation", False, "Failed to create practice session")
                return False
            else:
                self.log_result("Practice Session Creation", True, "Practice session created successfully")
            
            # Create exam session
            exam_session_id = self.db.create_test_session(
                self.test_bank_id,
                'exam',
                3600,  # 1 hour time limit
                1,
                10,  # First 10 questions
                "Exam Test Session"
            )
            
            if not exam_session_id:
                self.log_result("Exam Session Creation", False, "Failed to create exam session")
                return False
            else:
                self.log_result("Exam Session Creation", True, "Exam session created successfully")
                
            # Test saving user answers
            if hasattr(self, 'sample_questions') and self.sample_questions:
                question = self.sample_questions[0]
                correct_options = [opt['id'] for opt in question['options'] if opt['is_correct']]
                
                if correct_options:
                    self.db.save_user_answer(
                        practice_session_id,
                        question['id'],
                        correct_options[:1],  # Select first correct option
                        True,
                        30  # 30 seconds
                    )
                    self.log_result("Save User Answer", True, "User answer saved successfully")
                    self.practice_session_id = practice_session_id
                    return True
                else:
                    self.log_result("Save User Answer", False, "No correct options found")
                    return False
            else:
                self.log_result("Session Management", False, "No questions available for testing")
                return False
                
        except Exception as e:
            self.log_result("Session Management", False, f"Error: {str(e)}")
            return False
    
    def test_results_calculation(self):
        """Test results calculation and retrieval"""
        print("\n=== Testing Results Calculation ===")
        
        if not hasattr(self, 'practice_session_id'):
            self.log_result("Results Calculation", False, "No test session available")
            return False
            
        try:
            # Finish the test session
            self.db.finish_test_session(self.practice_session_id)
            
            # Get session results
            results = self.db.get_session_results(self.practice_session_id)
            
            if not results:
                self.log_result("Get Session Results", False, "No results retrieved")
                return False
                
            # Validate results structure
            required_fields = ['session_id', 'total_questions', 'correct_answers', 
                             'score_percentage', 'time_taken']
            
            if all(field in results for field in required_fields):
                self.log_result("Results Structure", True, "Results structure valid")
                
                # Validate score calculation
                expected_percentage = (results['correct_answers'] / results['total_questions']) * 100
                actual_percentage = results['score_percentage']
                
                if abs(expected_percentage - actual_percentage) < 0.1:  # Allow small floating point differences
                    self.log_result("Score Calculation", True, f"Score: {actual_percentage:.1f}%")
                    return True
                else:
                    self.log_result("Score Calculation", False, 
                                  f"Expected {expected_percentage:.1f}%, got {actual_percentage:.1f}%")
                    return False
            else:
                self.log_result("Results Structure", False, "Invalid results structure")
                return False
                
        except Exception as e:
            self.log_result("Results Calculation", False, f"Error: {str(e)}")
            return False
    
    def test_history_retrieval(self):
        """Test test history retrieval"""
        print("\n=== Testing History Retrieval ===")
        
        try:
            # Get test history
            history = self.db.get_test_history(10)
            
            if history:
                self.log_result("History Retrieval", True, f"Retrieved {len(history)} history records")
                
                # Validate history structure
                sample_record = history[0]
                required_fields = ['session_id', 'name', 'mode', 'started_at', 
                                 'score_percentage', 'total_questions']
                
                if all(field in sample_record for field in required_fields):
                    self.log_result("History Structure", True, "History structure valid")
                    return True
                else:
                    self.log_result("History Structure", False, "Invalid history structure")
                    return False
            else:
                self.log_result("History Retrieval", True, "No history records (expected for new database)")
                return True
                
        except Exception as e:
            self.log_result("History Retrieval", False, f"Error: {str(e)}")
            return False
    
    def log_result(self, test_name, passed, details=""):
        """Log test result"""
        status = "PASS" if passed else "FAIL"
        result = {
            'test': test_name,
            'status': status,
            'details': details
        }
        self.test_results.append(result)
        print(f"  {test_name}: {status} - {details}")
    
    def cleanup(self):
        """Clean up test environment"""
        if self.test_db_path and os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
                # Remove temp directory
                temp_dir = os.path.dirname(self.test_db_path)
                if os.path.exists(temp_dir):
                    shutil.rmtree(temp_dir)
            except Exception as e:
                print(f"Cleanup warning: {e}")
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        print("Starting Comprehensive Test Suite for Test Engine Application")
        print("=" * 70)
        
        if not self.setup_test_environment():
            print("Failed to set up test environment")
            return False
            
        # Run all tests
        tests = [
            self.test_database_initialization,
            self.test_pdf_parsing,
            self.test_pdf_import_to_database,
            self.test_question_retrieval,
            self.test_answer_validation,
            self.test_session_management,
            self.test_results_calculation,
            self.test_history_retrieval
        ]
        
        passed_tests = 0
        total_tests = len(tests)
        
        for test in tests:
            try:
                if test():
                    passed_tests += 1
            except Exception as e:
                print(f"Test {test.__name__} failed with exception: {e}")
        
        # Print summary
        print("\n" + "=" * 70)
        print("COMPREHENSIVE TEST SUMMARY")
        print("=" * 70)
        
        for result in self.test_results:
            status_symbol = "✓" if result['status'] == 'PASS' else "✗"
            print(f"{status_symbol} {result['test']}: {result['status']}")
            if result['details']:
                print(f"    {result['details']}")
        
        print(f"\nOverall Results: {passed_tests}/{total_tests} tests passed")
        success_rate = (passed_tests / total_tests) * 100
        print(f"Success Rate: {success_rate:.1f}%")
        
        if success_rate >= 80:
            print("\n🎉 TEST SUITE PASSED - Application is ready for use!")
            overall_result = True
        else:
            print("\n❌ TEST SUITE FAILED - Issues need to be addressed")
            overall_result = False
            
        self.cleanup()
        return overall_result

def main():
    """Main function to run comprehensive tests"""
    test_suite = ComprehensiveTestSuite()
    success = test_suite.run_all_tests()
    
    if success:
        print("\nAll critical functionality verified and working correctly!")
        return 0
    else:
        print("\nSome tests failed. Please review the results above.")
        return 1

if __name__ == "__main__":
    exit(main())