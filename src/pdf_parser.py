import re
import os
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from database import TestEngineDB
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

class PDFParser:
    def __init__(self, db: TestEngineDB):
        self.db = db
        self.logger = logging.getLogger(__name__)
        self.question_patterns = [
            # Pattern for numbered questions
            r'^(\d+)\s*[\.\)\-]\s*(.+?)(?=\n\s*[A-Z]\)|\n\s*\d+\s*[\.\)\-]|$)',
            # Pattern for questions starting with "Question"
            r'^Question\s+(\d+)\s*[:\-]?\s*(.+?)(?=\n\s*[A-Z]\)|\n\s*Question\s+\d+|$)',
            # Pattern for questions with Q prefix
            r'^Q\s*(\d+)\s*[:\-\.]?\s*(.+?)(?=\n\s*[A-Z]\)|\n\s*Q\s*\d+|$)',
            # Pattern for QUESTION format (uppercase)
            r'^QUESTION\s+(\d+)\s*[:\-]?\s*(.+?)(?=\n\s*[A-Z]\.|\n\s*QUESTION\s+\d+|$)'
        ]
        
        self.answer_patterns = [
            # Standard A) B) C) D) format
            r'^([A-Z])\s*[\)\.]\s*(.+?)(?=\n\s*[A-Z]\s*[\)\.]|\n\s*\d+|\n\s*Question|\n\s*Q\s*\d+|\n\s*QUESTION|$)',
            # Alternative a) b) c) d) format
            r'^([a-z])\s*[\)\.]\s*(.+?)(?=\n\s*[a-z]\s*[\)\.]|\n\s*\d+|\n\s*Question|\n\s*Q\s*\d+|\n\s*QUESTION|$)',
            # A. B. C. D. format (with periods)
            r'^([A-Z])\.\s*(.+?)(?=\n\s*[A-Z]\.\s*|\n\s*\d+|\n\s*Question|\n\s*Q\s*\d+|\n\s*QUESTION|\n\s*Answer|$)'
        ]
        
        self.correct_answer_patterns = [
            r'Answer\s*[:\-]?\s*([A-Za-z,\s]+)',
            r'Correct\s*[:\-]?\s*([A-Za-z,\s]+)',
            r'Solution\s*[:\-]?\s*([A-Za-z,\s]+)',
            r'\*\s*([A-Za-z])\s*\*',  # *A* format
            r'([A-Za-z])\s*\(correct\)',
            r'^Answer:\s*([A-Z])\s*$',  # Simple "Answer: D" format
        ]

    def check_dependencies(self) -> Tuple[bool, str]:
        """Check if required PDF parsing libraries are available"""
        if not PyPDF2 and not pdfplumber:
            return False, "PDF parsing requires PyPDF2 or pdfplumber. Please install with: pip install PyPDF2 pdfplumber"
        return True, ""

    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file with comprehensive error handling"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        if not file_path.lower().endswith('.pdf'):
            raise ValueError("File must be a PDF document")
        
        text = ""
        
        # Try pdfplumber first (better text extraction)
        if pdfplumber:
            try:
                with pdfplumber.open(file_path) as pdf:
                    if len(pdf.pages) == 0:
                        raise ValueError("PDF file appears to be empty or corrupted")
                    
                    for page_num, page in enumerate(pdf.pages):
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                        except Exception as page_error:
                            print(f"Warning: Failed to extract text from page {page_num + 1}: {page_error}")
                            continue
                            
                if text.strip():
                    return text
            except Exception as e:
                print(f"pdfplumber failed: {e}")
        
        # Fallback to PyPDF2
        if PyPDF2:
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    
                    if len(pdf_reader.pages) == 0:
                        raise ValueError("PDF file appears to be empty or corrupted")
                    
                    for page_num, page in enumerate(pdf_reader.pages):
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                        except Exception as page_error:
                            print(f"Warning: Failed to extract text from page {page_num + 1}: {page_error}")
                            continue
                            
                if text.strip():
                    return text
            except Exception as e:
                print(f"PyPDF2 failed: {e}")
        
        if not text.strip():
            raise ValueError("No readable text found in the PDF file. The file may be image-based or corrupted.")
        
        raise Exception("Failed to extract text from PDF")

    def clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        # Normalize line breaks first
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        # Remove page numbers and headers/footers
        text = re.sub(r'Page\s+\d+', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\d+\s+of\s+\d+', '', text, flags=re.IGNORECASE)
        # Remove extra spaces but preserve newlines
        text = re.sub(r'[ \t]+', ' ', text)  # Only collapse spaces and tabs
        text = re.sub(r'\n\s*\n', '\n\n', text)  # Normalize multiple newlines to double
        return text.strip()

    def parse_questions(self, text: str) -> List[Dict[str, Any]]:
        """Parse questions from text with error handling"""
        if not text or not text.strip():
            raise ValueError("No text provided for parsing")
        
        questions = []
        
        try:
            # Split text into potential question blocks
            blocks = self._split_into_blocks(text)
            
            if not blocks:
                raise ValueError("No recognizable question format found in the text")
            
            for i, block in enumerate(blocks):
                try:
                    question = self._parse_question_block(block)
                    if question:
                        questions.append(question)
                except Exception as e:
                    print(f"Warning: Failed to parse question block {i + 1}: {e}")
                    continue
            
            if not questions:
                raise ValueError("No valid questions could be parsed from the document")
                
        except Exception as e:
            if "No recognizable question format" in str(e) or "No valid questions" in str(e):
                raise e
            else:
                raise Exception(f"Error parsing questions: {str(e)}")
        
        return questions

    def _split_into_blocks(self, text: str) -> List[str]:
        """Split text into question blocks"""
        blocks = []
        
        # First try to split by QUESTION markers (handle cases where QUESTION may not be at line start)
        question_splits = re.split(r'(?=QUESTION\s+\d+)', text)
        if len(question_splits) > 1:
            for block in question_splits:
                block = block.strip()
                if block and ('QUESTION' in block or any(re.search(pattern, block, re.MULTILINE) for pattern in self.question_patterns)):
                    blocks.append(block)
            if blocks:
                return blocks
        
        # Try different splitting patterns
        for pattern in self.question_patterns:
            matches = re.finditer(pattern, text, re.MULTILINE | re.DOTALL)
            if matches:
                current_pos = 0
                for match in matches:
                    if match.start() > current_pos:
                        # Get text from current position to start of match
                        block_text = text[current_pos:match.end()]
                        if block_text.strip():
                            blocks.append(block_text.strip())
                    current_pos = match.end()
                
                # Add remaining text
                if current_pos < len(text):
                    remaining = text[current_pos:].strip()
                    if remaining:
                        blocks.append(remaining)
                break
        
        # If no pattern matched, try simple number-based splitting
        if not blocks:
            lines = text.split('\n')
            current_block = []
            
            for line in lines:
                line = line.strip()
                if re.match(r'^\d+\s*[\.\)\-]', line) and current_block:
                    # Start of new question
                    blocks.append('\n'.join(current_block))
                    current_block = [line]
                else:
                    current_block.append(line)
            
            if current_block:
                blocks.append('\n'.join(current_block))
        
        return blocks

    def _parse_question_block(self, block: str) -> Optional[Dict[str, Any]]:
        """Parse a single question block"""
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        if not lines:
            return None
        
        question_text = ""
        options = []
        correct_answers = []
        explanation = ""
        
        # Extract question number and text
        first_line = lines[0]
        question_match = None
        
        for pattern in self.question_patterns:
            question_match = re.match(pattern, first_line, re.DOTALL)
            if question_match:
                question_text = question_match.group(2).strip()
                break
        
        if not question_match:
            # Try to extract question without number
            question_text = first_line
        
        # Parse answer options and find correct answers
        option_lines = []
        explanation_lines = []
        in_explanation = False
        question_text_lines = []
        
        for line in lines[1:]:
            # Check if this is an explanation line
            if any(keyword in line.lower() for keyword in ['explanation', 'rationale', 'justification']):
                in_explanation = True
                explanation_lines.append(line)
                continue
            
            if in_explanation:
                explanation_lines.append(line)
                continue
            
            # Check for correct answer indicators first
            found_correct_answer = False
            for pattern in self.correct_answer_patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    correct_text = match.group(1).strip()
                    # Parse multiple correct answers (A, B, C format)
                    correct_letters = re.findall(r'[A-Za-z]', correct_text)
                    correct_answers.extend([letter.upper() for letter in correct_letters])
                    found_correct_answer = True
                    break
            
            if found_correct_answer:
                continue
            
            # Check if this is an answer option
            is_option = False
            for pattern in self.answer_patterns:
                if re.match(pattern, line):
                    option_lines.append(line)
                    is_option = True
                    break
            
            if not is_option:
                # If not an option or answer, might be part of question text
                if not option_lines and not correct_answers:
                    question_text_lines.append(line)
        
        # Add additional question text if found
        if question_text_lines:
            question_text += " " + " ".join(question_text_lines)
        
        # Parse options
        for i, option_line in enumerate(option_lines):
            for pattern in self.answer_patterns:
                match = re.match(pattern, option_line)
                if match:
                    option_letter = match.group(1).upper()
                    option_text = match.group(2).strip()
                    is_correct = option_letter in correct_answers
                    
                    options.append({
                        'option': option_letter,
                        'text': option_text,
                        'is_correct': is_correct,
                        'order': i + 1
                    })
                    break
        
        # Join explanation lines
        if explanation_lines:
            explanation = ' '.join(explanation_lines)
        
        # Determine question type
        question_type = 'select_all' if len(correct_answers) > 1 else 'multiple_choice'
        
        # Validate question
        if not question_text or not options:
            return None
        
        return {
            'question_text': question_text,
            'options': options,
            'correct_answers': correct_answers,
            'explanation': explanation,
            'question_type': question_type
        }

    def import_pdf_to_test_bank(self, file_path: str, test_bank_name: str, validate_with_ollama: bool = False, progress_callback=None) -> Tuple[bool, str, int]:
        """Import PDF questions to a test bank"""
        self.logger.info(f"Starting PDF import: {file_path} to test bank '{test_bank_name}', validation: {validate_with_ollama}")
        try:
            # Check dependencies
            if progress_callback:
                progress_callback("Initialization", "Checking dependencies...", 0, 5)
            deps_ok, deps_msg = self.check_dependencies()
            if not deps_ok:
                return False, deps_msg, 0
            
            # Extract text from PDF
            if progress_callback:
                progress_callback("Text Extraction", "Extracting text from PDF...", 1, 5)
            text = self.extract_text_from_pdf(file_path)
            if not text:
                return False, "No text could be extracted from the PDF", 0
            
            # Clean text
            if progress_callback:
                progress_callback("Text Processing", "Cleaning and processing text...", 2, 5)
            text = self.clean_text(text)
            
            # Auto-export PDF content as txt file
            self._export_pdf_as_txt(file_path, text)
            
            # Parse questions
            if progress_callback:
                progress_callback("Question Parsing", "Parsing questions from text...", 3, 5)
            questions = self.parse_questions(text)
            if not questions:
                return False, "No questions could be parsed from the PDF", 0
            
            # Validate with Ollama if requested
            validation_results = []
            if validate_with_ollama:
                if progress_callback:
                    progress_callback("Ollama Validation", f"Starting validation with Ollama (mistral model)...", 0, len(questions))
                print("Validating questions with Ollama...")
                
                start_time = time.time()
                for i, question_data in enumerate(questions):
                    current_progress = f"Validating question {i+1}/{len(questions)}..."
                    if progress_callback:
                        elapsed = time.time() - start_time
                        if i > 0:
                            avg_time = elapsed / i
                            remaining = (len(questions) - i) * avg_time
                            eta = f"ETA: {int(remaining//60)}m {int(remaining%60)}s"
                            progress_callback("Ollama Validation", f"{current_progress} {eta}", i, len(questions))
                        else:
                            progress_callback("Ollama Validation", current_progress, i, len(questions))
                    
                    print(current_progress)
                    validation = self._validate_with_ollama(question_data)
                    validation_results.append(validation)
                    
                    if validation['success']:
                        confidence = validation['validation'].get('confidence', 0)
                        is_correct = validation['validation'].get('is_correct', True)
                        result_msg = f"  Confidence: {confidence}/10, Correct: {is_correct}"
                        print(result_msg)
                        self.logger.info(f"Question {i+1} validated: Confidence {confidence}/10, Correct: {is_correct}")
                        if progress_callback:
                            progress_callback("Ollama Validation", f"Question {i+1}: Validated (Confidence: {confidence}/10)", i+1, len(questions))
                    else:
                        error_msg = f"  Validation failed: {validation['error']}"
                        print(error_msg)
                        self.logger.warning(f"Question {i+1} validation failed: {validation['error']}")
                        if progress_callback:
                            progress_callback("Ollama Validation", f"Question {i+1}: Validation failed - {validation['error']}", i+1, len(questions))
                        # Continue without validation - this is optional
            
            # Create test bank
            if progress_callback:
                progress_callback("Database Operations", "Creating test bank...", 4, 5)
            test_bank_id = self.db.create_test_bank(test_bank_name, f"Imported from {os.path.basename(file_path)}")
            
            # Add questions to database
            if progress_callback:
                progress_callback("Database Operations", "Saving questions to database...", 5, 5)
            imported_count = 0
            for i, question_data in enumerate(questions):
                try:
                    if progress_callback and i % 5 == 0:  # Update every 5 questions to avoid too many updates
                        progress_callback("Database Operations", f"Saving question {i+1}/{len(questions)} to database...", 5, 5)
                    
                    question_id = self.db.add_question(
                        test_bank_id,
                        question_data['question_text'],
                        question_data['question_type'],
                        question_data['explanation']
                    )
                    
                    # Add answer options
                    for option in question_data['options']:
                        self.db.add_answer_option(
                            question_id,
                            option['text'],
                            option['is_correct'],
                            option['order']
                        )
                    
                    imported_count += 1
                except Exception as e:
                    print(f"Failed to import question: {e}")
                    self.logger.error(f"Failed to import question {i+1}: {e}")
                    continue
            
            self.logger.info(f"PDF import completed: {imported_count} questions imported to test bank '{test_bank_name}'")
            return True, f"Successfully imported {imported_count} questions", imported_count
            
        except Exception as e:
            self.logger.error(f"Error importing PDF {file_path}: {str(e)}")
            return False, f"Error importing PDF: {str(e)}", 0
    
    def _export_pdf_as_txt(self, pdf_path: str, extracted_text: str):
        """Export PDF content as txt file in raw_files folder"""
        try:
            import os
            from datetime import datetime
            
            # Create raw_files directory if it doesn't exist
            project_root = os.path.dirname(os.path.dirname(__file__))
            raw_files_dir = os.path.join(project_root, "raw_files")
            os.makedirs(raw_files_dir, exist_ok=True)
            
            # Generate filename
            pdf_basename = os.path.splitext(os.path.basename(pdf_path))[0]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            txt_filename = f"{pdf_basename}_extracted_{timestamp}.txt"
            txt_path = os.path.join(raw_files_dir, txt_filename)
            
            # Write extracted text to file
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(f"Extracted from: {os.path.basename(pdf_path)}\n")
                f.write(f"Extraction Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 50 + "\n\n")
                f.write(extracted_text)
            
            print(f"PDF content exported to: {txt_path}")
            
        except Exception as e:
             print(f"Failed to export PDF as txt: {e}")
    
    def _validate_with_ollama(self, question_data: dict) -> dict:
        """Validate question and answer using Ollama API"""
        try:
            import requests
            import json
            
            # Prepare prompt for Ollama
            question_text = question_data['question_text']
            options = question_data['options']
            correct_options = [opt for opt in options if opt['is_correct']]
            explanation = question_data.get('explanation', '')
            
            # Create validation prompt
            prompt = f"""Please analyze this multiple choice question and provide feedback:

Question: {question_text}

Options:
"""
            for i, option in enumerate(options, 1):
                prompt += f"{chr(64+i)}) {option['text']}\n"
            
            prompt += f"\nProvided Correct Answer(s): {', '.join([opt['text'] for opt in correct_options])}\n"
            if explanation:
                prompt += f"\nProvided Explanation: {explanation}\n"
            
            prompt += """\nPlease evaluate this question and answer, then respond with JSON in this exact format:
{
    "is_correct": true,
    "confidence": 8,
    "feedback": "Your assessment here",
    "suggested_explanation": "Improved explanation if needed"
}

Evaluate:
1. Is the correct answer actually correct?
2. Is the explanation accurate and helpful?
3. Provide a confidence score (1-10) for the correctness."""
            
            # Check if Ollama is available first
            try:
                health_response = requests.get('http://localhost:11434/api/tags', timeout=5)
                if health_response.status_code != 200:
                    self.logger.warning("Ollama service not available for validation")
                    return {
                        'success': False,
                        'error': 'Ollama service not available'
                    }
            except requests.exceptions.RequestException:
                self.logger.warning("Ollama service not running for validation")
                return {
                    'success': False,
                    'error': 'Ollama service not running'
                }
            
            # Call Ollama API with fallback models (in order of preference)
            # Get default model from settings, fallback to mistral:latest
            default_model = self.db.get_setting('ollama_default_model') or 'mistral:latest'
            
            # Create models list with default first, then fallbacks
            fallback_models = ['mistral:latest', 'deepseek-coder:latest', 'llama2:latest', 'qwen2.5:latest']
            models_to_try = [default_model] + [m for m in fallback_models if m != default_model]
            
            response = None
            for model in models_to_try:
                try:
                    response = requests.post(
                        'http://localhost:11434/api/generate',
                        json={
                            'model': model,
                            'prompt': prompt,
                            'stream': False,
                            'format': 'json'
                        },
                        timeout=30
                    )
                    if response.status_code == 200:
                        self.logger.debug(f"Ollama validation using model: {model}")
                        break
                except requests.exceptions.RequestException:
                    self.logger.debug(f"Ollama model {model} failed, trying next")
                    continue
            
            if not response or response.status_code != 200:
                self.logger.error("No compatible Ollama models available for validation")
                return {
                    'success': False,
                    'error': 'No compatible models available'
                }
            
            if response.status_code == 200:
                result = response.json()
                try:
                    validation_result = json.loads(result['response'])
                    return {
                        'success': True,
                        'validation': validation_result
                    }
                except json.JSONDecodeError:
                    self.logger.error("Invalid JSON response from Ollama during validation")
                    return {
                        'success': False,
                        'error': 'Invalid JSON response from Ollama'
                    }
            else:
                self.logger.error(f"Ollama API error during validation: {response.status_code}")
                return {
                    'success': False,
                    'error': f'Ollama API error: {response.status_code}'
                }
                
        except requests.exceptions.ConnectionError:
            self.logger.warning("Ollama service unavailable - validation skipped")
            return {
                'success': False,
                'error': 'Ollama service unavailable - validation skipped'
            }
        except Exception as e:
            self.logger.error(f"Validation error: {str(e)}")
            return {
                'success': False,
                'error': f'Validation error - continuing without validation: {str(e)}'
            }
      
    def import_txt_to_test_bank(self, file_path: str, test_bank_name: str, validate_with_ollama: bool = False, progress_callback=None) -> Tuple[bool, str, int]:
        """Import TXT questions to a test bank"""
        self.logger.info(f"Starting TXT import: {file_path} to test bank '{test_bank_name}', validation: {validate_with_ollama}")
        try:
            # Read text from file
            if progress_callback:
                progress_callback("File Reading", "Reading text file...", 0, 4)
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            if not text.strip():
                return False, "The text file is empty", 0
            
            # Clean text
            if progress_callback:
                progress_callback("Text Processing", "Cleaning and processing text...", 1, 4)
            text = self.clean_text(text)
            
            # Parse questions
            if progress_callback:
                progress_callback("Question Parsing", "Parsing questions from text...", 2, 4)
            questions = self.parse_questions(text)
            if not questions:
                return False, "No questions could be parsed from the text file", 0
            
            # Validate with Ollama if requested
            validation_results = []
            if validate_with_ollama:
                if progress_callback:
                    progress_callback("Ollama Validation", f"Starting validation with Ollama (mistral model)...", 0, len(questions))
                print("Validating questions with Ollama...")
                
                start_time = time.time()
                for i, question_data in enumerate(questions):
                    current_progress = f"Validating question {i+1}/{len(questions)}..."
                    if progress_callback:
                        elapsed = time.time() - start_time
                        if i > 0:
                            avg_time = elapsed / i
                            remaining = (len(questions) - i) * avg_time
                            eta = f"ETA: {int(remaining//60)}m {int(remaining%60)}s"
                            progress_callback("Ollama Validation", f"{current_progress} {eta}", i, len(questions))
                        else:
                            progress_callback("Ollama Validation", current_progress, i, len(questions))
                    
                    print(current_progress)
                    validation = self._validate_with_ollama(question_data)
                    validation_results.append(validation)
                    
                    if validation['success']:
                        confidence = validation['validation'].get('confidence', 0)
                        is_correct = validation['validation'].get('is_correct', True)
                        result_msg = f"  Confidence: {confidence}/10, Correct: {is_correct}"
                        print(result_msg)
                        self.logger.info(f"TXT Question {i+1} validated: Confidence {confidence}/10, Correct: {is_correct}")
                        if progress_callback:
                            progress_callback("Ollama Validation", f"Question {i+1}: Validated (Confidence: {confidence}/10)", i+1, len(questions))
                    else:
                        error_msg = f"  Validation failed: {validation['error']}"
                        print(error_msg)
                        self.logger.warning(f"TXT Question {i+1} validation failed: {validation['error']}")
                        if progress_callback:
                            progress_callback("Ollama Validation", f"Question {i+1}: Validation failed - {validation['error']}", i+1, len(questions))
                        # Continue without validation - this is optional
            
            # Create test bank
            if progress_callback:
                progress_callback("Database Operations", "Creating test bank...", 3, 4)
            test_bank_id = self.db.create_test_bank(test_bank_name, f"Imported from {os.path.basename(file_path)}")
            
            # Add questions to database
            if progress_callback:
                progress_callback("Database Operations", "Saving questions to database...", 4, 4)
            imported_count = 0
            for i, question_data in enumerate(questions):
                try:
                    if progress_callback and i % 5 == 0:  # Update every 5 questions to avoid too many updates
                        progress_callback("Database Operations", f"Saving question {i+1}/{len(questions)} to database...", 4, 4)
                    
                    question_id = self.db.add_question(
                        test_bank_id,
                        question_data['question_text'],
                        question_data['question_type'],
                        question_data['explanation']
                    )
                    
                    # Add answer options
                    for option in question_data['options']:
                        self.db.add_answer_option(
                            question_id,
                            option['text'],
                            option['is_correct'],
                            option['order']
                        )
                    
                    imported_count += 1
                except Exception as e:
                    print(f"Failed to import question: {e}")
                    self.logger.error(f"Failed to import TXT question {i+1}: {e}")
                    continue
            
            self.logger.info(f"TXT import completed: {imported_count} questions imported to test bank '{test_bank_name}'")
            return True, f"Successfully imported {imported_count} questions", imported_count
            
        except Exception as e:
            self.logger.error(f"Error importing TXT file '{file_path}': {str(e)}")
            return False, f"Error importing text file: {str(e)}", 0
    
    def import_file_to_test_bank(self, file_path: str, test_bank_name: str, validate_with_ollama: bool = False, progress_callback=None) -> Tuple[bool, str, int]:
        """Import questions from any supported file type"""
        file_extension = os.path.splitext(file_path)[1].lower()
        
        if file_extension == '.pdf':
            return self.import_pdf_to_test_bank(file_path, test_bank_name, validate_with_ollama, progress_callback)
        elif file_extension == '.txt':
            return self.import_txt_to_test_bank(file_path, test_bank_name, validate_with_ollama, progress_callback)
        else:
            # Try to read as text file first
            try:
                return self.import_txt_to_test_bank(file_path, test_bank_name, validate_with_ollama, progress_callback)
            except:
                return False, f"Unsupported file type: {file_extension}", 0

class PDFImportDialog:
    def __init__(self, parent, db: TestEngineDB):
        self.parent = parent
        self.db = db
        self.parser = PDFParser(db)
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Import Questions from PDF")
        self.dialog.geometry("600x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the import dialog UI"""
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Title
        ttk.Label(main_frame, text="Import Questions from PDF", font=('Arial', 14, 'bold')).pack(pady=(0, 20))
        
        # File selection
        file_frame = ttk.Frame(main_frame)
        file_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(file_frame, text="PDF File:").pack(anchor=tk.W)
        
        file_input_frame = ttk.Frame(file_frame)
        file_input_frame.pack(fill=tk.X, pady=5)
        
        self.file_var = tk.StringVar()
        self.file_entry = ttk.Entry(file_input_frame, textvariable=self.file_var, state="readonly")
        self.file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(file_input_frame, text="Browse", command=self.browse_file).pack(side=tk.RIGHT, padx=(10, 0))
        
        # Test bank name
        name_frame = ttk.Frame(main_frame)
        name_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(name_frame, text="Test Bank Name:").pack(anchor=tk.W)
        self.name_var = tk.StringVar()
        ttk.Entry(name_frame, textvariable=self.name_var).pack(fill=tk.X, pady=5)
        
        # Instructions
        instructions_frame = ttk.Frame(main_frame)
        instructions_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(instructions_frame, text="Instructions:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        instructions_text = (
            "• PDF should contain questions in numbered format (1. 2. 3. etc.)\n"
            "• Answer options should be labeled A) B) C) D) or a) b) c) d)\n"
            "• Correct answers should be indicated with 'Answer: A' or similar\n"
            "• Multiple correct answers are supported (Answer: A, B, C)\n"
            "• Questions with multiple correct answers will be treated as 'select all' type"
        )
        ttk.Label(instructions_frame, text=instructions_text, justify=tk.LEFT, wraplength=550).pack(anchor=tk.W, pady=5)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, mode='indeterminate')
        self.progress_bar.pack(fill=tk.X, pady=(0, 15))
        
        # Status label
        self.status_var = tk.StringVar(value="Ready to import")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var)
        self.status_label.pack(anchor=tk.W, pady=(0, 20))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        self.import_button = ttk.Button(button_frame, text="Import", command=self.import_pdf)
        self.import_button.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy).pack(side=tk.LEFT)
        
    def browse_file(self):
        """Browse for PDF file"""
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            initialdir="../raw_files"
        )
        
        if file_path:
            self.file_var.set(file_path)
            # Auto-generate test bank name from filename
            if not self.name_var.get():
                filename = os.path.splitext(os.path.basename(file_path))[0]
                # Clean filename for test bank name
                clean_name = re.sub(r'[^a-zA-Z0-9\s\-_]', '', filename)
                clean_name = re.sub(r'\s+', ' ', clean_name).strip()
                self.name_var.set(clean_name)
    
    def import_pdf(self):
        """Import the selected PDF"""
        file_path = self.file_var.get()
        test_bank_name = self.name_var.get().strip()
        
        if not file_path:
            messagebox.showerror("Error", "Please select a PDF file")
            return
            
        if not test_bank_name:
            messagebox.showerror("Error", "Please enter a test bank name")
            return
        
        if not os.path.exists(file_path):
            messagebox.showerror("Error", "Selected file does not exist")
            return
        
        # Disable import button and start progress
        self.import_button.configure(state="disabled")
        self.progress_bar.start()
        self.status_var.set("Importing PDF...")
        
        # Run import in separate thread to avoid blocking UI
        import threading
        thread = threading.Thread(target=self._import_worker, args=(file_path, test_bank_name))
        thread.daemon = True
        thread.start()
    
    def _import_worker(self, file_path: str, test_bank_name: str):
        """Worker thread for PDF import"""
        try:
            success, message, count = self.parser.import_pdf_to_test_bank(file_path, test_bank_name)
            
            # Update UI in main thread
            self.dialog.after(0, self._import_complete, success, message, count)
            
        except Exception as e:
            self.dialog.after(0, self._import_complete, False, f"Unexpected error: {str(e)}", 0)
    
    def _import_complete(self, success: bool, message: str, count: int):
        """Handle import completion"""
        self.progress_bar.stop()
        self.import_button.configure(state="normal")
        
        if success:
            self.status_var.set(f"Import completed: {count} questions imported")
            messagebox.showinfo("Import Successful", message)
            self.result = {'success': True, 'count': count}
            self.dialog.destroy()
        else:
            self.status_var.set(f"Import failed: {message}")
            messagebox.showerror("Import Failed", message)

def show_import_dialog(parent, db: TestEngineDB):
    """Show the PDF import dialog"""
    dialog = PDFImportDialog(parent, db)
    parent.wait_window(dialog.dialog)
    return dialog.result