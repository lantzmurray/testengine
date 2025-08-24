import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import json
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from database import TestEngineDB
import threading
import os
import logging

class TestEngineApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Test Engine")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Set up window close event handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)
        
        # Create necessary directories on first run
        self.ensure_directories_exist()
        
        # Initialize database with error handling
        try:
            self.db = TestEngineDB()
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to initialize database: {str(e)}")
            self.root.destroy()
            return
        
        # Application state
        self.current_session_id = None
        self.current_questions = []
        self.current_question_index = 0
        self.selected_answers = {}
        self.question_start_time = None
        self.session_start_time = None
        self.timer_running = False
        self.time_limit = None
        self.remaining_time = 0
        self.test_mode = "practice"  # "practice" or "exam"
        self.question_answered = False
        self.test_completed = False
        self.test_in_progress = False
        self.passing_threshold = 80.0  # 80% passing grade
        
        # Theme settings
        self.current_theme = self.db.get_setting('theme') or 'light'
        self.themes = {
            'light': {
                'bg': '#ffffff',
                'fg': '#000000',
                'select_bg': '#0078d4',
                'select_fg': '#ffffff',
                'button_bg': '#f0f0f0',
                'button_fg': '#000000',
                'entry_bg': '#ffffff',
                'entry_fg': '#000000'
            },
            'dark': {
                'bg': '#2d2d2d',
                'fg': '#ffffff',
                'select_bg': '#0078d4',
                'select_fg': '#ffffff',
                'button_bg': '#404040',
                'button_fg': '#ffffff',
                'entry_bg': '#404040',
                'entry_fg': '#ffffff'
            }
        }
        
        # Setup logging
        self.setup_logging()
        
        self.setup_ui()
        self.apply_theme()
        self.show_main_menu()
    
    def setup_logging(self):
        """Setup logging to logs.txt file"""
        log_file = os.path.join(os.getcwd(), 'logs.txt')
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()  # Also log to console
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("Test Engine application started")
    
    def show_error(self, title: str, message: str):
        """Show user-friendly error message"""
        messagebox.showerror(title, message)
        self.logger.error(f"{title}: {message}")
        
    def setup_ui(self):
        """Setup the main UI structure"""
        # Main container
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header frame for title and theme toggle
        self.header_frame = ttk.Frame(self.main_frame)
        self.header_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.title_label = ttk.Label(self.header_frame, text="Test Engine", font=('Arial', 16, 'bold'))
        self.title_label.pack(side=tk.LEFT)
        
        self.theme_button = ttk.Button(self.header_frame, text="🌙", command=self.toggle_theme, width=3)
        self.theme_button.pack(side=tk.RIGHT)
        
        # Timer frame
        self.timer_frame = ttk.Frame(self.header_frame)
        self.timer_frame.pack(side=tk.RIGHT, padx=(0, 10))
        
        self.timer_label = ttk.Label(self.timer_frame, text="", font=('Arial', 12, 'bold'))
        self.timer_label.pack()
        
        # Timer controls
        timer_control_frame = ttk.Frame(self.timer_frame)
        timer_control_frame.pack(pady=2)
        
        self.timer_button = ttk.Button(timer_control_frame, text="Start Timer", command=self.toggle_timer, width=10)
        self.timer_button.pack(side=tk.LEFT, padx=2)
        
        self.reset_timer_button = ttk.Button(timer_control_frame, text="Reset", command=self.reset_timer, width=8)
        self.reset_timer_button.pack(side=tk.LEFT, padx=2)
        
        # Additional timer variables
        self.elapsed_time = 0
        self.timer_job = None
        
        # Content frame (will be switched between different views)
        self.content_frame = ttk.Frame(self.main_frame)
        self.content_frame.pack(fill=tk.BOTH, expand=True)
        
    def apply_theme(self):
        """Apply the current theme to the application"""
        theme = self.themes[self.current_theme]
        
        # Configure root window
        self.root.configure(bg=theme['bg'])
        
        # Update theme button
        self.theme_button.configure(text="☀️" if self.current_theme == 'dark' else "🌙")
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure styles for current theme
        style.configure('TFrame', background=theme['bg'])
        style.configure('TLabel', background=theme['bg'], foreground=theme['fg'])
        style.configure('TButton', background=theme['button_bg'], foreground=theme['button_fg'])
        style.configure('TEntry', fieldbackground=theme['entry_bg'], foreground=theme['entry_fg'])
        style.configure('TCheckbutton', background=theme['bg'], foreground=theme['fg'])
        style.configure('TRadiobutton', background=theme['bg'], foreground=theme['fg'])
        style.configure('TCombobox', fieldbackground=theme['entry_bg'], foreground=theme['entry_fg'])
        
        # Map styles for different states
        style.map('TButton',
                 background=[('active', theme['select_bg'])],
                 foreground=[('active', theme['select_fg'])])
        
    def toggle_theme(self):
        """Toggle between light and dark themes"""
        self.current_theme = 'dark' if self.current_theme == 'light' else 'light'
        self.db.set_setting('theme', self.current_theme)
        self.apply_theme()
        
    def clear_content_frame(self):
        """Clear the content frame"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
    def show_main_menu(self):
        """Show the main menu"""
        self.clear_content_frame()
        self.timer_label.configure(text="")
        
        menu_frame = ttk.Frame(self.content_frame)
        menu_frame.pack(expand=True)
        
        ttk.Label(menu_frame, text="Welcome to Test Engine", font=('Arial', 20, 'bold')).pack(pady=20)
        
        button_frame = ttk.Frame(menu_frame)
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="Start Test", command=self.show_test_selection, width=20).pack(pady=5)
        ttk.Button(button_frame, text="Manage Test Banks", command=self.show_test_bank_management, width=20).pack(pady=5)
        ttk.Button(button_frame, text="Import Questions", command=self.show_import_dialog, width=20).pack(pady=5)
        ttk.Button(button_frame, text="View Results", command=self.show_test_history, width=20).pack(pady=5)
        ttk.Button(button_frame, text="Settings", command=self.show_settings_dialog, width=20).pack(pady=5)
        ttk.Button(button_frame, text="Exit", command=self.root.quit, width=20).pack(pady=5)
        
    def show_test_selection(self):
        """Show test selection screen"""
        try:
            self.clear_content_frame()
            
            selection_frame = ttk.Frame(self.content_frame)
            selection_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
            
            ttk.Label(selection_frame, text="Select Test Configuration", font=('Arial', 16, 'bold')).pack(pady=(0, 20))
            
            # Test bank selection
            ttk.Label(selection_frame, text="Test Bank:").pack(anchor=tk.W)
            self.test_bank_var = tk.StringVar()
            self.test_bank_combo = ttk.Combobox(selection_frame, textvariable=self.test_bank_var, state="readonly", width=50)
            self.test_bank_combo.pack(fill=tk.X, pady=(5, 15))
            
            # Load test banks
            test_banks = self.db.get_test_banks()
        except Exception as e:
            messagebox.showerror("Error Loading Test Banks", f"Failed to load test banks: {str(e)}")
            return
        if test_banks:
            self.test_bank_combo['values'] = [f"{tb['id']}: {tb['name']}" for tb in test_banks]
            self.test_bank_combo.current(0)
        
        # Test mode selection
        ttk.Label(selection_frame, text="Test Mode:").pack(anchor=tk.W)
        mode_frame = ttk.Frame(selection_frame)
        mode_frame.pack(fill=tk.X, pady=(5, 15))
        
        self.mode_var = tk.StringVar(value="practice")
        ttk.Radiobutton(mode_frame, text="Practice Mode (see answers immediately)", variable=self.mode_var, value="practice", command=self.on_mode_change).pack(anchor=tk.W)
        ttk.Radiobutton(mode_frame, text="Exam Mode (timed test, see results at end)", variable=self.mode_var, value="exam", command=self.on_mode_change).pack(anchor=tk.W)
        
        # Timer settings for exam mode
        self.timer_settings_frame = ttk.Frame(mode_frame)
        self.timer_settings_frame.pack(anchor=tk.W, pady=5)
        
        ttk.Label(self.timer_settings_frame, text="Auto-timer for exam mode:").pack(side=tk.LEFT)
        self.auto_timer_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.timer_settings_frame, text="Enable", variable=self.auto_timer_var).pack(side=tk.LEFT, padx=5)
        
        # Initially hide timer settings
        self.timer_settings_frame.pack_forget()
        
        # Time limit
        ttk.Label(selection_frame, text="Time Limit (minutes, 0 for no limit):").pack(anchor=tk.W)
        self.time_limit_var = tk.StringVar(value="0")
        ttk.Entry(selection_frame, textvariable=self.time_limit_var, width=10).pack(anchor=tk.W, pady=(5, 15))
        
        # Question range
        range_frame = ttk.Frame(selection_frame)
        range_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(range_frame, text="Question Range:").pack(anchor=tk.W)
        range_input_frame = ttk.Frame(range_frame)
        range_input_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(range_input_frame, text="Start Question:").pack(side=tk.LEFT)
        self.start_question_var = tk.StringVar(value="1")
        start_entry = ttk.Entry(range_input_frame, textvariable=self.start_question_var, width=10)
        start_entry.pack(side=tk.LEFT, padx=(5, 15))
        
        ttk.Label(range_input_frame, text="End Question (0 for all):").pack(side=tk.LEFT)
        self.end_question_var = tk.StringVar(value="0")
        end_entry = ttk.Entry(range_input_frame, textvariable=self.end_question_var, width=10)
        end_entry.pack(side=tk.LEFT, padx=5)
        
        # Update question range when test bank is selected
        def update_question_range(*args):
            selected = self.test_bank_var.get()
            if selected and ":" in selected:
                try:
                    test_bank_id = int(selected.split(':')[0])
                    questions = self.db.get_questions(test_bank_id)
                    max_questions = len(questions)
                    if max_questions > 0 and self.end_question_var.get() == "0":
                        self.end_question_var.set(str(max_questions))
                except (ValueError, IndexError):
                    pass
        
        self.test_bank_var.trace('w', update_question_range)
        
        # Buttons
        button_frame = ttk.Frame(selection_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(button_frame, text="Start Test", command=self.start_test).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Back to Menu", command=self.show_main_menu).pack(side=tk.LEFT)
        
    def start_test(self):
        """Start the selected test"""
        try:
            # Validate inputs
            if not self.test_bank_var.get():
                messagebox.showerror("Error", "Please select a test bank")
                return
                
            test_bank_id = int(self.test_bank_var.get().split(':')[0])
            self.test_mode = self.mode_var.get()
            
            time_limit = int(self.time_limit_var.get()) if self.time_limit_var.get() else 0
            self.time_limit = time_limit * 60 if time_limit > 0 else None  # Convert to seconds
            
            start_question = int(self.start_question_var.get()) if self.start_question_var.get() else 1
            end_question = int(self.end_question_var.get()) if self.end_question_var.get() and int(self.end_question_var.get()) > 0 else None
            
            # Load questions
            try:
                self.current_questions = self.db.get_questions(test_bank_id, start_question, end_question)
            except Exception as e:
                messagebox.showerror("Database Error", f"Failed to load questions: {str(e)}")
                return
            
            if not self.current_questions:
                messagebox.showerror("Error", "No questions found in the selected range")
                return
            
            # Create test session
            self.current_session_id = self.db.create_test_session(
                test_bank_id, self.test_mode, time_limit, start_question, end_question
            )
            
            # Initialize test state
            self.current_question_index = 0
            self.selected_answers = {}
            self.session_start_time = time.time()
            self.remaining_time = self.time_limit if self.time_limit else 0
            
            # Start timer based on mode
            if self.test_mode == "exam" and self.time_limit:
                self.timer_running = True
                self.update_timer()
            elif self.test_mode == "practice":
                # Start manual timer for practice mode
                self.reset_timer()
                if hasattr(self, 'auto_timer_var') and self.auto_timer_var.get():
                    self.start_manual_timer()
            
            # Mark test as in progress
            self.test_in_progress = True
            self.show_question()
            
        except ValueError as e:
            messagebox.showerror("Error", "Please enter valid numbers for time limit and question range")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start test: {str(e)}")
    
    def show_question(self):
        """Display the current question"""
        if self.current_question_index >= len(self.current_questions):
            self.finish_test()
            return
            
        self.clear_content_frame()
        self.question_start_time = time.time()
        
        question = self.current_questions[self.current_question_index]
        
        question_frame = ttk.Frame(self.content_frame)
        question_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Progress info
        progress_text = f"Question {self.current_question_index + 1} of {len(self.current_questions)}"
        if self.test_mode == "exam":
            progress_text += f" | Mode: {self.test_mode.title()}"
        ttk.Label(question_frame, text=progress_text, font=('Arial', 12)).pack(anchor=tk.W, pady=(0, 10))
        
        # Question text
        question_text_frame = ttk.Frame(question_frame)
        question_text_frame.pack(fill=tk.X, pady=(0, 20))
        
        question_label = ttk.Label(question_text_frame, text=question['question_text'], 
                                  font=('Arial', 12), wraplength=800, justify=tk.LEFT)
        question_label.pack(anchor=tk.W)
        
        # Answer options
        self.answer_vars = []
        options_frame = ttk.Frame(question_frame)
        options_frame.pack(fill=tk.X, pady=(0, 20))
        
        if question['question_type'] == 'multiple_choice':
            # Radio buttons for single choice
            self.answer_var = tk.StringVar()
            for i, option in enumerate(question['options']):
                rb = ttk.Radiobutton(options_frame, text=option['text'], 
                                    variable=self.answer_var, value=str(option['id']))
                rb.pack(anchor=tk.W, pady=2)
                
            # Restore previous selection if any
            if question['id'] in self.selected_answers:
                self.answer_var.set(str(self.selected_answers[question['id']][0]))
                
        else:  # select_all
            # Checkboxes for multiple choice
            for i, option in enumerate(question['options']):
                var = tk.BooleanVar()
                cb = ttk.Checkbutton(options_frame, text=option['text'], variable=var)
                cb.pack(anchor=tk.W, pady=2)
                self.answer_vars.append((option['id'], var))
                
            # Restore previous selections if any
            if question['id'] in self.selected_answers:
                selected_ids = self.selected_answers[question['id']]
                for option_id, var in self.answer_vars:
                    if option_id in selected_ids:
                        var.set(True)
        
        # Navigation and action buttons
        nav_frame = ttk.Frame(question_frame)
        nav_frame.pack(fill=tk.X, pady=20)
        
        if self.current_question_index > 0:
            ttk.Button(nav_frame, text="Previous", command=self.previous_question).pack(side=tk.LEFT)
            
        # Submit/Check answer button (changes based on mode)
        submit_text = "Check Answer" if self.test_mode == "practice" else "Submit Answer"
        ttk.Button(nav_frame, text=submit_text, command=self.submit_answer).pack(side=tk.LEFT, padx=10)
        
        if self.current_question_index < len(self.current_questions) - 1:
            ttk.Button(nav_frame, text="Next", command=self.next_question).pack(side=tk.LEFT)
        else:
            ttk.Button(nav_frame, text="Finish Test", command=self.finish_test).pack(side=tk.LEFT)
            
        ttk.Button(nav_frame, text="Exit Test", command=self.exit_test).pack(side=tk.RIGHT)
        
        # Answer feedback frame (for practice mode)
        if self.test_mode == "practice":
            self.feedback_frame = ttk.Frame(question_frame)
            self.feedback_frame.pack(fill=tk.X, pady=5)
            
            self.feedback_label = ttk.Label(self.feedback_frame, text="", font=('Arial', 10, 'bold'))
            self.feedback_label.pack(anchor=tk.W)
            
            self.explanation_label = ttk.Label(self.feedback_frame, text="", wraplength=600, justify=tk.LEFT)
            self.explanation_label.pack(anchor=tk.W, pady=5)
    
    def submit_answer(self):
        """Submit the current answer"""
        try:
            question = self.current_questions[self.current_question_index]
            
            # Get selected answers
            if question['question_type'] == 'multiple_choice':
                if not self.answer_var.get():
                    messagebox.showwarning("Warning", "Please select an answer")
                    return
                selected_ids = [int(self.answer_var.get())]
            else:  # select_all
                selected_ids = [option_id for option_id, var in self.answer_vars if var.get()]
                if not selected_ids:
                    messagebox.showwarning("Warning", "Please select at least one answer")
                    return
            
            # Store the answer
            self.selected_answers[question['id']] = selected_ids
            
            # Check if answer is correct
            correct_ids = [opt['id'] for opt in question['options'] if opt['is_correct']]
            is_correct = set(selected_ids) == set(correct_ids)
            
            # Calculate time spent
            time_spent = int(time.time() - self.question_start_time) if self.question_start_time else 0
            
            # Save to database
            try:
                self.db.save_user_answer(self.current_session_id, question['id'], selected_ids, is_correct, time_spent)
            except Exception as e:
                messagebox.showerror("Database Error", f"Failed to save answer: {str(e)}")
                return
        except Exception as e:
            messagebox.showerror("Submit Error", f"Failed to submit answer: {str(e)}")
            return
        
        # Show feedback in practice mode
        if self.test_mode == "practice":
            self.show_answer_feedback(is_correct, correct_ids, question)
        else:
            self.next_question()
    
    def show_answer_feedback(self, is_correct: bool, correct_ids: List[int], question: Dict[str, Any]):
        """Show answer feedback in practice mode"""
        if self.test_mode == "practice" and hasattr(self, 'feedback_frame'):
            # Show inline feedback for practice mode
            result_text = "✓ Correct!" if is_correct else "✗ Incorrect"
            self.feedback_label.config(text=result_text, foreground="green" if is_correct else "red")
            
            # Show correct answers if incorrect
            if not is_correct:
                correct_options = [opt['text'] for opt in question['options'] if opt['id'] in correct_ids]
                correct_text = "Correct: " + ", ".join(correct_options)
                self.explanation_label.config(text=correct_text)
            
            # Show explanation if available
            if question.get('explanation'):
                explanation_text = f"Explanation: {question['explanation']}"
                if hasattr(self, 'explanation_label'):
                    current_text = self.explanation_label.cget('text')
                    if current_text:
                        self.explanation_label.config(text=current_text + "\n" + explanation_text)
                    else:
                        self.explanation_label.config(text=explanation_text)
        else:
            # Fallback to popup window for exam mode or if inline feedback not available
            feedback_window = tk.Toplevel(self.root)
            feedback_window.title("Answer Feedback")
            feedback_window.geometry("500x400")
            feedback_window.transient(self.root)
            feedback_window.grab_set()
            
            # Apply theme to feedback window
            theme = self.themes[self.current_theme]
            feedback_window.configure(bg=theme['bg'])
            
            main_frame = ttk.Frame(feedback_window)
            main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            
            # Result
            result_text = "✓ Correct!" if is_correct else "✗ Incorrect"
            result_label = ttk.Label(main_frame, text=result_text, font=('Arial', 14, 'bold'))
            result_label.pack(pady=(0, 10))
            
            # Correct answers
            ttk.Label(main_frame, text="Correct Answer(s):", font=('Arial', 12, 'bold')).pack(anchor=tk.W, pady=(10, 5))
            
            for option in question['options']:
                if option['id'] in correct_ids:
                    ttk.Label(main_frame, text=f"• {option['text']}", wraplength=450).pack(anchor=tk.W, padx=10)
            
            # Explanation if available
            if question.get('explanation'):
                ttk.Label(main_frame, text="Explanation:", font=('Arial', 12, 'bold')).pack(anchor=tk.W, pady=(15, 5))
                ttk.Label(main_frame, text=question['explanation'], wraplength=450, justify=tk.LEFT).pack(anchor=tk.W, padx=10)
            
            # Continue button
            ttk.Button(main_frame, text="Continue", command=lambda: [feedback_window.destroy(), self.next_question()]).pack(pady=20)
    
    def next_question(self):
        """Move to the next question"""
        if self.current_question_index < len(self.current_questions) - 1:
            self.current_question_index += 1
            self.question_answered = False
            self.clear_feedback()
            self.show_question()
        else:
            # Last question reached
            if self.test_mode == "exam":
                self.finish_test()
            else:
                messagebox.showinfo("Test Complete", "You have reached the end of the test!")
                self.finish_test()
    
    def previous_question(self):
        """Move to the previous question"""
        if self.current_question_index > 0:
            self.current_question_index -= 1
            question_id = self.current_questions[self.current_question_index]['id']
            self.question_answered = question_id in self.selected_answers
            self.clear_feedback()
            self.show_question()
    
    def finish_test(self):
        """Finish the current test"""
        self.finish_test_with_grading()
    
    def finish_test_with_grading(self):
        """Finish the current test with comprehensive grading"""
        if not self.current_session_id:
            return
            
        # Stop all timers
        self.timer_running = False
        if hasattr(self, 'timer_job') and self.timer_job:
            self.root.after_cancel(self.timer_job)
            
        # Mark test as no longer in progress
        self.test_in_progress = False
        self.test_completed = True
            
        # Calculate results
        total_time = int(time.time() - self.session_start_time) if self.session_start_time else 0
        total_questions = len(self.current_questions)
        answered_questions = len(self.selected_answers)
        correct_count = sum(1 for q_id in self.selected_answers 
                          if self.is_answer_correct(q_id))
        
        # Calculate grade percentage
        grade_percentage = (correct_count / total_questions) * 100 if total_questions > 0 else 0
        
        # Determine pass/fail status
        passed = grade_percentage >= self.passing_threshold
        
        # Save results
        self.db.complete_test_session(self.current_session_id, correct_count, total_time)
        
        # Show graded results
        self.show_graded_test_results(grade_percentage, passed, answered_questions, total_questions)
    
    def is_answer_correct(self, question_id: int) -> bool:
        """Check if the answer for a question is correct"""
        question = next((q for q in self.current_questions if q['id'] == question_id), None)
        if not question or question_id not in self.selected_answers:
            return False
            
        selected_ids = set(self.selected_answers[question_id])
        correct_ids = set(opt['id'] for opt in question['options'] if opt['is_correct'])
        return selected_ids == correct_ids
    
    def show_test_results(self):
        """Show comprehensive test results"""
        results = self.db.get_test_results(self.current_session_id)
        if not results:
            return
            
        self.clear_content_frame()
        self.timer_label.configure(text="")
        
        results_frame = ttk.Frame(self.content_frame)
        results_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        ttk.Label(results_frame, text="Test Results", font=('Arial', 18, 'bold')).pack(pady=(0, 20))
        
        # Results summary
        summary_frame = ttk.Frame(results_frame)
        summary_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(summary_frame, text=f"Test Bank: {results['test_bank_name']}", font=('Arial', 12)).pack(anchor=tk.W)
        ttk.Label(summary_frame, text=f"Mode: {results['mode'].title()}", font=('Arial', 12)).pack(anchor=tk.W)
        ttk.Label(summary_frame, text=f"Score: {results['correct_answers']}/{results['total_questions']} ({results['score_percentage']:.1f}%)", 
                 font=('Arial', 12, 'bold')).pack(anchor=tk.W)
        
        if results['time_taken']:
            minutes, seconds = divmod(results['time_taken'], 60)
            ttk.Label(summary_frame, text=f"Time Taken: {minutes}m {seconds}s", font=('Arial', 12)).pack(anchor=tk.W)
        
        # Grade display
        percentage = results['score_percentage']
        if percentage >= 90:
            grade = "Excellent! 🌟"
        elif percentage >= 80:
            grade = "Good! 👍"
        elif percentage >= 70:
            grade = "Fair 📚"
        else:
            grade = "Needs Improvement 📖"
        
        ttk.Label(summary_frame, text=grade, font=('Arial', 14, 'bold')).pack(anchor=tk.W, pady=10)
        
        # Statistics section
        stats_frame = ttk.LabelFrame(results_frame, text="Statistics")
        stats_frame.pack(fill=tk.X, pady=10)
        
        avg_time = results.get('avg_time_per_question', 0)
        stats_text = f"Average time per question: {avg_time:.1f} seconds\n"
        stats_text += f"Questions answered: {results.get('total_answered', 0)}\n"
        stats_text += f"Verified correct: {results.get('verified_correct_answers', 0)}"
        
        ttk.Label(stats_frame, text=stats_text, font=('Arial', 10), justify=tk.LEFT).pack(padx=10, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(results_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(button_frame, text="Review Answers", command=self.review_answers).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Export Results", command=lambda: self.export_test_results_to_txt(self.current_session_id)).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="View History", command=self.show_results_history).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Take Another Test", command=self.show_test_selection).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Main Menu", command=self.show_main_menu).pack(side=tk.LEFT)
    
    def show_graded_test_results(self, grade_percentage: float, passed: bool, answered_questions: int, total_questions: int):
        """Show comprehensive graded test results with pass/fail status"""
        results = self.db.get_test_results(self.current_session_id)
        if not results:
            return
            
        self.clear_content_frame()
        self.timer_label.configure(text="")
        
        results_frame = ttk.Frame(self.content_frame)
        results_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        # Title with pass/fail status
        title_text = "🎉 TEST PASSED!" if passed else "❌ TEST FAILED"
        title_color = "green" if passed else "red"
        
        title_label = ttk.Label(results_frame, text=title_text, font=('Arial', 20, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Configure title color (note: ttk doesn't support foreground color directly)
        style = ttk.Style()
        if passed:
            style.configure("Pass.TLabel", foreground="green")
            title_label.configure(style="Pass.TLabel")
        else:
            style.configure("Fail.TLabel", foreground="red")
            title_label.configure(style="Fail.TLabel")
        
        ttk.Label(results_frame, text="Final Grade Report", font=('Arial', 16, 'bold')).pack(pady=(0, 20))
        
        # Grade summary with enhanced information
        summary_frame = ttk.Frame(results_frame)
        summary_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(summary_frame, text=f"Test Bank: {results['test_bank_name']}", font=('Arial', 12)).pack(anchor=tk.W)
        ttk.Label(summary_frame, text=f"Mode: {results['mode'].title()}", font=('Arial', 12)).pack(anchor=tk.W)
        
        # Grade information
        grade_frame = ttk.LabelFrame(summary_frame, text="Grade Details")
        grade_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(grade_frame, text=f"Final Score: {grade_percentage:.1f}%", font=('Arial', 14, 'bold')).pack(anchor=tk.W, padx=10, pady=5)
        ttk.Label(grade_frame, text=f"Passing Threshold: {self.passing_threshold}%", font=('Arial', 12)).pack(anchor=tk.W, padx=10)
        ttk.Label(grade_frame, text=f"Result: {'PASSED' if passed else 'FAILED'}", font=('Arial', 12, 'bold')).pack(anchor=tk.W, padx=10)
        
        # Question breakdown
        breakdown_frame = ttk.LabelFrame(summary_frame, text="Question Breakdown")
        breakdown_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(breakdown_frame, text=f"Total Questions: {total_questions}", font=('Arial', 12)).pack(anchor=tk.W, padx=10, pady=2)
        ttk.Label(breakdown_frame, text=f"Questions Answered: {answered_questions}", font=('Arial', 12)).pack(anchor=tk.W, padx=10, pady=2)
        ttk.Label(breakdown_frame, text=f"Questions Skipped: {total_questions - answered_questions}", font=('Arial', 12)).pack(anchor=tk.W, padx=10, pady=2)
        ttk.Label(breakdown_frame, text=f"Correct Answers: {results['correct_answers']}", font=('Arial', 12)).pack(anchor=tk.W, padx=10, pady=2)
        ttk.Label(breakdown_frame, text=f"Incorrect Answers: {answered_questions - results['correct_answers']}", font=('Arial', 12)).pack(anchor=tk.W, padx=10, pady=2)
        
        # Time information
        if results['time_taken']:
            minutes, seconds = divmod(results['time_taken'], 60)
            ttk.Label(summary_frame, text=f"Time Taken: {minutes}m {seconds}s", font=('Arial', 12)).pack(anchor=tk.W, pady=5)
        
        # Performance feedback
        feedback_frame = ttk.LabelFrame(results_frame, text="Performance Feedback")
        feedback_frame.pack(fill=tk.X, pady=10)
        
        if passed:
            if grade_percentage >= 95:
                feedback = "Outstanding performance! You have mastered this material. 🌟"
            elif grade_percentage >= 90:
                feedback = "Excellent work! You have a strong understanding of the material. 👍"
            elif grade_percentage >= 85:
                feedback = "Good job! You passed with a solid understanding. 📚"
            else:
                feedback = "You passed! Consider reviewing areas where you had difficulty. ✅"
        else:
            if grade_percentage >= 70:
                feedback = "Close! You're almost there. Review the material and try again. 📖"
            elif grade_percentage >= 50:
                feedback = "You need more study time. Focus on the fundamentals. 📝"
            else:
                feedback = "Significant study required. Consider additional resources and practice. 🔄"
        
        ttk.Label(feedback_frame, text=feedback, font=('Arial', 11), wraplength=700, justify=tk.LEFT).pack(padx=10, pady=10)
        
        # Statistics section
        stats_frame = ttk.LabelFrame(results_frame, text="Additional Statistics")
        stats_frame.pack(fill=tk.X, pady=10)
        
        avg_time = results.get('avg_time_per_question', 0)
        stats_text = f"Average time per question: {avg_time:.1f} seconds\n"
        stats_text += f"Completion rate: {(answered_questions/total_questions)*100:.1f}%"
        
        ttk.Label(stats_frame, text=stats_text, font=('Arial', 10), justify=tk.LEFT).pack(padx=10, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(results_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(button_frame, text="Review Answers", command=self.review_answers).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Export Results", command=lambda: self.export_test_results_to_txt(self.current_session_id)).pack(side=tk.LEFT, padx=(0, 10))
        
        if not passed:
            ttk.Button(button_frame, text="Retake Test", command=self.show_test_selection).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="View History", command=self.show_results_history).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Take Another Test", command=self.show_test_selection).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Main Menu", command=self.show_main_menu).pack(side=tk.LEFT)
    
    def review_answers(self):
        """Show detailed answer review"""
        # This would show a detailed review of all answers
        # For now, just show a simple message
        messagebox.showinfo("Review", "Answer review feature will be implemented in the next version")
    
    def show_results_history(self):
        """Show test results history"""
        self.show_test_history()
    
    def exit_test(self):
        """Exit the current test"""
        if messagebox.askyesno("Exit Test", "Are you sure you want to exit the test? Your progress will be lost."):
            self.timer_running = False
            self.show_main_menu()
    
    def update_timer(self):
        """Update the timer display for exam mode"""
        if not self.timer_running or not self.time_limit:
            return
            
        elapsed = time.time() - self.session_start_time
        self.remaining_time = max(0, self.time_limit - elapsed)
        
        if self.remaining_time <= 0:
            self.timer_running = False
            messagebox.showwarning("Time's Up!", "Time limit reached. Test will be submitted automatically.")
            self.finish_test()
            return
        
        # Format time display
        minutes, seconds = divmod(int(self.remaining_time), 60)
        time_text = f"Time: {minutes:02d}:{seconds:02d}"
        
        # Warning when 5 minutes left
        if int(self.remaining_time) == 300:  # 5 minutes
            messagebox.showwarning("Time Warning", "5 minutes remaining!")
        
        # Change color when time is running low
        if self.remaining_time <= 300:  # 5 minutes
            time_text = f"⚠️ {time_text}"
            
        self.timer_label.configure(text=time_text)
        
        # Schedule next update
        self.root.after(1000, self.update_timer)
    
    def show_test_bank_management(self):
        """Show test bank management interface"""
        self.clear_content_frame()
        
        management_frame = ttk.Frame(self.content_frame)
        management_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        ttk.Label(management_frame, text="Test Bank Management", font=('Arial', 16, 'bold')).pack(pady=(0, 20))
        
        # Test bank list
        ttk.Label(management_frame, text="Existing Test Banks:").pack(anchor=tk.W)
        
        # Listbox with scrollbar
        list_frame = ttk.Frame(management_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 15))
        
        self.bank_listbox = tk.Listbox(list_frame)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.bank_listbox.yview)
        self.bank_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.bank_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Load test banks
        self.refresh_test_bank_list()
        
        # Buttons
        button_frame = ttk.Frame(management_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Create New", command=self.create_test_bank).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Delete Selected", command=self.delete_test_bank).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Back to Menu", command=self.show_main_menu).pack(side=tk.LEFT)
        
    def refresh_test_bank_list(self):
        """Refresh the test bank list"""
        try:
            self.bank_listbox.delete(0, tk.END)
            test_banks = self.db.get_test_banks()
            for bank in test_banks:
                self.bank_listbox.insert(tk.END, f"{bank['name']} (ID: {bank['id']})")
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to load test banks: {str(e)}")
    
    def create_test_bank(self):
        """Create a new test bank"""
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("New Test Bank")
            dialog.geometry("400x200")
            dialog.transient(self.root)
            dialog.grab_set()
            
            ttk.Label(dialog, text="Test Bank Name:").pack(pady=10)
            name_var = tk.StringVar()
            ttk.Entry(dialog, textvariable=name_var, width=40).pack(pady=5)
            
            ttk.Label(dialog, text="Description:").pack(pady=(10, 0))
            desc_var = tk.StringVar()
            ttk.Entry(dialog, textvariable=desc_var, width=40).pack(pady=5)
            
            def create_bank():
                try:
                    name = name_var.get().strip()
                    if name:
                        self.db.create_test_bank(name, desc_var.get().strip())
                        self.refresh_test_bank_list()
                        dialog.destroy()
                        messagebox.showinfo("Success", "Test bank created successfully!")
                    else:
                        messagebox.showerror("Error", "Please enter a test bank name")
                except Exception as e:
                    self.show_error("Create Test Bank Error", f"Failed to create test bank: {str(e)}")
            
            button_frame = ttk.Frame(dialog)
            button_frame.pack(pady=20)
            ttk.Button(button_frame, text="Create", command=create_bank).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        except Exception as e:
            self.show_error("Dialog Error", f"Failed to open create test bank dialog: {str(e)}")
    
    def delete_test_bank(self):
        """Delete selected test bank"""
        selection = self.bank_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a test bank to delete")
            return
        
        bank_text = self.bank_listbox.get(selection[0])
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{bank_text}'?"):
            try:
                # Extract ID from the text
                bank_id = int(bank_text.split("ID: ")[1].rstrip(")"))
                self.db.delete_test_bank(bank_id)
                self.refresh_test_bank_list()
                messagebox.showinfo("Success", "Test bank deleted successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete test bank: {str(e)}")
    
    def show_import_dialog(self):
        """Show PDF import dialog with comprehensive error handling"""
        try:
            file_path = filedialog.askopenfilename(
                title="Select PDF or TXT File",
                filetypes=[("PDF files", "*.pdf"), ("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if not file_path:
                return  # User cancelled
            
            # Validate file exists and is readable
            if not os.path.exists(file_path):
                self.show_error("File Error", "Selected file does not exist")
                return
            
            if not os.access(file_path, os.R_OK):
                self.show_error("File Error", "Cannot read the selected file. Check file permissions.")
                return
            
            # Show enhanced progress dialog with cancel functionality
            progress_dialog = self.create_enhanced_progress_dialog()
            if not progress_dialog:
                return  # User cancelled or error occurred
            
            # Import questions from PDF
            try:
                from pdf_parser import PDFParser
                parser = PDFParser(self.db)
                
                # Create custom dialog for test bank name and validation option
                config_dialog = tk.Toplevel(self.root)
                config_dialog.title("Import Configuration")
                config_dialog.geometry("400x200")
                config_dialog.transient(self.root)
                config_dialog.grab_set()
                
                # Center the dialog
                config_dialog.update_idletasks()
                x = (config_dialog.winfo_screenwidth() // 2) - (400 // 2)
                y = (config_dialog.winfo_screenheight() // 2) - (200 // 2)
                config_dialog.geometry(f"400x200+{x}+{y}")
                
                # Test bank name
                ttk.Label(config_dialog, text="Test Bank Name:").pack(pady=(20, 5))
                name_var = tk.StringVar(value=os.path.splitext(os.path.basename(file_path))[0])
                name_entry = ttk.Entry(config_dialog, textvariable=name_var, width=40)
                name_entry.pack(pady=5)
                
                # Ollama validation checkbox
                # Supports available models: deepseek-coder, llama2, mistral, qwen2.5
                validate_var = tk.BooleanVar()
                validate_checkbox = ttk.Checkbutton(
                    config_dialog, 
                    text="Validate questions with Ollama (optional - uses available models)",
                    variable=validate_var
                )
                validate_checkbox.pack(pady=10)
                
                # Result variables
                result = {'confirmed': False, 'name': '', 'validate': False}
                
                def on_ok():
                    if name_var.get().strip():
                        result['confirmed'] = True
                        result['name'] = name_var.get().strip()
                        result['validate'] = validate_var.get()
                        config_dialog.destroy()
                    else:
                        messagebox.showerror("Error", "Please enter a test bank name")
                
                def on_cancel():
                    config_dialog.destroy()
                
                # Buttons
                button_frame = ttk.Frame(config_dialog)
                button_frame.pack(pady=20)
                ttk.Button(button_frame, text="OK", command=on_ok).pack(side=tk.LEFT, padx=5)
                ttk.Button(button_frame, text="Cancel", command=on_cancel).pack(side=tk.LEFT, padx=5)
                
                # Wait for dialog to close
                config_dialog.wait_window()
                
                if not result['confirmed']:
                    progress_dialog.destroy()
                    return
                
                test_bank_name = result['name']
                validate_with_ollama = result['validate']
                
                # Create enhanced progress callback for real-time updates
                def progress_callback(message, current, total):
                    def update_ui():
                        if progress_dialog and progress_dialog.winfo_exists() and not progress_dialog.cancelled:
                            # Update the enhanced progress dialog
                            step_text = f"Processing {current}/{total}"
                            self.update_progress_dialog(progress_dialog, step_text, current, total, message)
                            
                            # Log the progress
                            self.logger.info(f"Progress: {current}/{total} - {message}")
                    
                    self.root.after(0, update_ui)
                
                # Initialize progress dialog
                self.add_status_message(progress_dialog, "🚀 Starting file processing...")
                self.update_progress_dialog(progress_dialog, "Initializing...", 0, 1)
                
                # Run import in a separate thread to prevent UI freezing
                def import_worker():
                    try:
                        # Create a cancellable progress callback
                        def cancellable_progress_callback(message, current, total):
                            if progress_dialog.cancelled:
                                raise InterruptedError("Processing cancelled by user")
                            progress_callback(message, current, total)
                        
                        # Use the unified import method with cancellable progress callback
                        success, message, count = parser.import_file_to_test_bank(
                            file_path, test_bank_name, validate_with_ollama, cancellable_progress_callback
                        )
                        
                        if progress_dialog.cancelled:
                            self.root.after(0, lambda: self.import_cancelled(progress_dialog))
                        elif success:
                            self.root.after(0, lambda: self.import_success_with_naming(count, progress_dialog, test_bank_name))
                        else:
                            self.root.after(0, lambda: self.import_error("Import Error", message, progress_dialog))
                    except InterruptedError:
                        self.root.after(0, lambda: self.import_cancelled(progress_dialog))
                    except FileNotFoundError as e:
                        self.root.after(0, lambda: self.import_error("File Not Found", str(e), progress_dialog))
                    except ValueError as e:
                        self.root.after(0, lambda: self.import_error("Invalid File Format", str(e), progress_dialog))
                    except Exception as e:
                        self.root.after(0, lambda: self.import_error("Import Error", f"Failed to import file: {str(e)}", progress_dialog))
                
                thread = threading.Thread(target=import_worker)
                thread.daemon = True
                thread.start()
                
            except ImportError:
                progress_dialog.destroy()
                self.show_error("Module Error", "PDF parser module not available")
            except Exception as e:
                progress_dialog.destroy()
                self.show_error("Import Error", f"Failed to initialize PDF parser: {str(e)}")
                
        except Exception as e:
            self.show_error("Dialog Error", f"Failed to open import dialog: {str(e)}")
    
    def import_success(self, count, progress_dialog):
        """Handle successful PDF import"""
        try:
            if progress_dialog and progress_dialog.winfo_exists():
                progress_dialog.destroy()
            messagebox.showinfo("Success", f"Successfully imported {count} questions!")
            self.refresh_test_bank_list()
        except Exception as e:
            self.show_error("Success Handler Error", f"Import succeeded but failed to update UI: {str(e)}")
    
    def import_cancelled(self, progress_dialog):
        """Handle cancelled import"""
        try:
            if progress_dialog and progress_dialog.winfo_exists():
                progress_dialog.destroy()
            messagebox.showinfo("Import Cancelled", "File processing was cancelled. No questions were imported.")
        except Exception as e:
            print(f"Error handling cancelled import: {e}")
    
    def import_success_with_naming(self, count, progress_dialog, original_name):
        """Handle successful import with option to rename test bank"""
        try:
            # Update progress dialog to show completion
            if progress_dialog and progress_dialog.winfo_exists():
                self.add_status_message(progress_dialog, f"✅ Successfully processed {count} questions!")
                self.update_progress_dialog(progress_dialog, "Processing Complete", 1, 1, "")
                
                # Change cancel button to close button
                progress_dialog.cancel_button.config(text="Close", bg=self.colors['button_bg'], 
                                                    command=lambda: progress_dialog.destroy())
            
            # Show custom naming dialog
            naming_result = self.show_test_bank_naming_dialog(original_name, count)
            
            if naming_result['confirmed'] and naming_result['new_name'] != original_name:
                # Rename the test bank
                try:
                    self.db.rename_test_bank(original_name, naming_result['new_name'])
                    final_name = naming_result['new_name']
                    self.add_status_message(progress_dialog, f"📝 Test bank renamed to: {final_name}")
                except Exception as e:
                    self.show_error("Rename Error", f"Failed to rename test bank: {str(e)}")
                    final_name = original_name
            else:
                final_name = original_name
            
            # Close progress dialog
            if progress_dialog and progress_dialog.winfo_exists():
                progress_dialog.destroy()
            
            # Show success message
            messagebox.showinfo("Import Complete", 
                              f"Successfully imported {count} questions to test bank '{final_name}'!")
            
            # Refresh the test bank list
            self.refresh_test_bank_list()
            
        except Exception as e:
            self.show_error("Success Handler Error", f"Import succeeded but failed to update UI: {str(e)}")
    
    def show_test_bank_naming_dialog(self, current_name, question_count):
        """Show dialog for renaming test bank after successful import"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Test Bank Naming")
        dialog.geometry("500x300")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (300 // 2)
        dialog.geometry(f"500x300+{x}+{y}")
        
        # Configure colors
        dialog.configure(bg=self.colors['bg'])
        
        # Main frame
        main_frame = tk.Frame(dialog, bg=self.colors['bg'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_frame, text="Import Successful!", 
                              font=('Arial', 16, 'bold'),
                              bg=self.colors['bg'], fg='#28a745')
        title_label.pack(pady=(0, 10))
        
        # Success message
        success_msg = tk.Label(main_frame, 
                              text=f"Successfully imported {question_count} questions!",
                              font=('Arial', 12),
                              bg=self.colors['bg'], fg=self.colors['fg'])
        success_msg.pack(pady=(0, 20))
        
        # Current name info
        current_label = tk.Label(main_frame, text="Current test bank name:", 
                                font=('Arial', 10, 'bold'),
                                bg=self.colors['bg'], fg=self.colors['fg'])
        current_label.pack(anchor='w')
        
        current_name_label = tk.Label(main_frame, text=current_name, 
                                     font=('Arial', 10),
                                     bg=self.colors['entry_bg'], fg=self.colors['fg'],
                                     relief='sunken', padx=10, pady=5)
        current_name_label.pack(fill='x', pady=(5, 15))
        
        # New name input
        new_name_label = tk.Label(main_frame, text="Enter new name (optional):", 
                                 font=('Arial', 10, 'bold'),
                                 bg=self.colors['bg'], fg=self.colors['fg'])
        new_name_label.pack(anchor='w')
        
        name_var = tk.StringVar(value=current_name)
        name_entry = tk.Entry(main_frame, textvariable=name_var, 
                             font=('Arial', 10),
                             bg=self.colors['entry_bg'], fg=self.colors['fg'])
        name_entry.pack(fill='x', pady=(5, 15))
        name_entry.select_range(0, 'end')
        name_entry.focus()
        
        # Instructions
        instructions = tk.Label(main_frame, 
                               text="You can rename the test bank or keep the current name.",
                               font=('Arial', 9),
                               bg=self.colors['bg'], fg=self.colors['fg'])
        instructions.pack(pady=(0, 20))
        
        # Result variable
        result = {'confirmed': False, 'new_name': current_name}
        
        def on_save():
            new_name = name_var.get().strip()
            if new_name:
                result['confirmed'] = True
                result['new_name'] = new_name
                dialog.destroy()
            else:
                messagebox.showerror("Error", "Please enter a valid test bank name")
        
        def on_keep():
            result['confirmed'] = True
            result['new_name'] = current_name
            dialog.destroy()
        
        # Button frame
        button_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        button_frame.pack(fill='x')
        
        # Buttons
        save_button = tk.Button(button_frame, text="Save with New Name", 
                               font=('Arial', 10, 'bold'),
                               bg='#28a745', fg='white',
                               command=on_save)
        save_button.pack(side='right', padx=(5, 0))
        
        keep_button = tk.Button(button_frame, text="Keep Current Name", 
                               font=('Arial', 10),
                               bg=self.colors['button_bg'], fg=self.colors['button_fg'],
                               command=on_keep)
        keep_button.pack(side='right', padx=(5, 0))
        
        # Bind Enter key to save
        dialog.bind('<Return>', lambda e: on_save())
        
        # Wait for dialog to close
        dialog.wait_window()
        
        return result
    
    def create_enhanced_progress_dialog(self):
        """Create enhanced progress dialog with cancel functionality and detailed step tracking"""
        try:
            progress_dialog = tk.Toplevel(self.root)
            progress_dialog.title("File Processing Progress")
            progress_dialog.geometry("600x400")
            progress_dialog.transient(self.root)
            progress_dialog.grab_set()
            progress_dialog.resizable(False, False)
            
            # Center the dialog
            progress_dialog.update_idletasks()
            x = (progress_dialog.winfo_screenwidth() // 2) - (600 // 2)
            y = (progress_dialog.winfo_screenheight() // 2) - (400 // 2)
            progress_dialog.geometry(f"600x400+{x}+{y}")
            
            # Configure colors
            progress_dialog.configure(bg=self.colors['bg'])
            
            # Main frame
            main_frame = tk.Frame(progress_dialog, bg=self.colors['bg'])
            main_frame.pack(fill='both', expand=True, padx=20, pady=20)
            
            # Title
            title_label = tk.Label(main_frame, text="Processing File", 
                                  font=('Arial', 16, 'bold'),
                                  bg=self.colors['bg'], fg=self.colors['fg'])
            title_label.pack(pady=(0, 20))
            
            # Current step label
            step_label = tk.Label(main_frame, text="Initializing...", 
                                 font=('Arial', 12),
                                 bg=self.colors['bg'], fg=self.colors['fg'])
            step_label.pack(pady=(0, 10))
            
            # Progress bar frame
            progress_frame = tk.Frame(main_frame, bg=self.colors['bg'])
            progress_frame.pack(fill='x', pady=(0, 15))
            
            # Overall progress bar
            overall_progress = ttk.Progressbar(progress_frame, mode='determinate')
            overall_progress.pack(fill='x', pady=(0, 5))
            
            # Progress percentage label
            progress_label = tk.Label(progress_frame, text="0%", 
                                     font=('Arial', 10),
                                     bg=self.colors['bg'], fg=self.colors['fg'])
            progress_label.pack()
            
            # Detailed status frame with scrollable text
            status_frame = tk.Frame(main_frame, bg=self.colors['bg'])
            status_frame.pack(fill='both', expand=True, pady=(0, 15))
            
            tk.Label(status_frame, text="Processing Details:", 
                    font=('Arial', 10, 'bold'),
                    bg=self.colors['bg'], fg=self.colors['fg']).pack(anchor='w')
            
            # Create scrollable text widget for detailed status
            text_frame = tk.Frame(status_frame, bg=self.colors['bg'])
            text_frame.pack(fill='both', expand=True, pady=(5, 0))
            
            status_text = tk.Text(text_frame, height=8, width=70, 
                                 font=('Consolas', 9),
                                 bg=self.colors['entry_bg'], fg=self.colors['fg'],
                                 state='disabled', wrap='word')
            scrollbar = ttk.Scrollbar(text_frame, orient='vertical', command=status_text.yview)
            status_text.configure(yscrollcommand=scrollbar.set)
            
            status_text.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
            
            # Time and ETA frame
            time_frame = tk.Frame(main_frame, bg=self.colors['bg'])
            time_frame.pack(fill='x', pady=(0, 15))
            
            elapsed_label = tk.Label(time_frame, text="Elapsed: 0s", 
                                    font=('Arial', 10),
                                    bg=self.colors['bg'], fg=self.colors['fg'])
            elapsed_label.pack(side='left')
            
            eta_label = tk.Label(time_frame, text="ETA: Calculating...", 
                                font=('Arial', 10),
                                bg=self.colors['bg'], fg=self.colors['fg'])
            eta_label.pack(side='right')
            
            # Button frame
            button_frame = tk.Frame(main_frame, bg=self.colors['bg'])
            button_frame.pack(fill='x')
            
            # Cancel button
            cancel_button = tk.Button(button_frame, text="Cancel Processing", 
                                     font=('Arial', 10, 'bold'),
                                     bg='#dc3545', fg='white',
                                     command=lambda: self.cancel_processing(progress_dialog))
            cancel_button.pack(side='right', padx=(10, 0))
            
            # Minimize button
            minimize_button = tk.Button(button_frame, text="Minimize", 
                                       font=('Arial', 10),
                                       bg=self.colors['button_bg'], fg=self.colors['button_fg'],
                                       command=lambda: progress_dialog.iconify())
            minimize_button.pack(side='left')
            
            # Store references for updates
            progress_dialog.step_label = step_label
            progress_dialog.overall_progress = overall_progress
            progress_dialog.progress_label = progress_label
            progress_dialog.status_text = status_text
            progress_dialog.elapsed_label = elapsed_label
            progress_dialog.eta_label = eta_label
            progress_dialog.cancel_button = cancel_button
            progress_dialog.cancelled = False
            progress_dialog.start_time = time.time()
            
            return progress_dialog
            
        except Exception as e:
            self.show_error("Dialog Error", f"Failed to create progress dialog: {str(e)}")
            return None
    
    def cancel_processing(self, progress_dialog):
        """Handle cancel button click"""
        result = messagebox.askyesno("Cancel Processing", 
                                    "Are you sure you want to cancel the file processing?\n\n"
                                    "This will stop the import and no questions will be saved.")
        if result:
            progress_dialog.cancelled = True
            progress_dialog.cancel_button.config(text="Cancelling...", state='disabled')
            self.add_status_message(progress_dialog, "❌ Processing cancelled by user")
    
    def add_status_message(self, progress_dialog, message):
        """Add a timestamped message to the status text widget"""
        try:
            if hasattr(progress_dialog, 'status_text'):
                timestamp = time.strftime("%H:%M:%S")
                formatted_message = f"[{timestamp}] {message}\n"
                
                progress_dialog.status_text.config(state='normal')
                progress_dialog.status_text.insert('end', formatted_message)
                progress_dialog.status_text.see('end')
                progress_dialog.status_text.config(state='disabled')
        except Exception as e:
            print(f"Error adding status message: {e}")
    
    def update_progress_dialog(self, progress_dialog, step_text, current, total, detail_message=""):
        """Update the enhanced progress dialog with current progress"""
        try:
            if not progress_dialog or not progress_dialog.winfo_exists():
                return
            
            # Update step label
            progress_dialog.step_label.config(text=step_text)
            
            # Update progress bar and percentage
            if total > 0:
                percentage = (current / total) * 100
                progress_dialog.overall_progress['value'] = percentage
                progress_dialog.progress_label.config(text=f"{percentage:.1f}%")
            
            # Update elapsed time
            elapsed = time.time() - progress_dialog.start_time
            progress_dialog.elapsed_label.config(text=f"Elapsed: {int(elapsed)}s")
            
            # Calculate and update ETA
            if current > 0 and total > 0:
                avg_time_per_item = elapsed / current
                remaining_items = total - current
                eta_seconds = remaining_items * avg_time_per_item
                eta_text = f"ETA: {int(eta_seconds//60)}m {int(eta_seconds%60)}s"
                progress_dialog.eta_label.config(text=eta_text)
            
            # Add detailed message if provided
            if detail_message:
                self.add_status_message(progress_dialog, detail_message)
            
            # Force update
            progress_dialog.update_idletasks()
            
        except Exception as e:
            print(f"Error updating progress dialog: {e}")
    
    def import_error(self, title, message, progress_dialog):
        """Handle PDF import error"""
        try:
            if progress_dialog and progress_dialog.winfo_exists():
                progress_dialog.destroy()
            self.show_error(title, message)
        except Exception as e:
            print(f"Error in error handler: {e}")  # Fallback logging
    
    def show_test_history(self):
        """Show comprehensive test history window"""
        history_window = tk.Toplevel(self.root)
        history_window.title("Test History")
        history_window.geometry("800x600")
        history_window.configure(bg=self.colors['bg'])
        
        # Main frame
        main_frame = tk.Frame(history_window, bg=self.colors['bg'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_frame, text="Test History", 
                              font=('Arial', 16, 'bold'),
                              bg=self.colors['bg'], fg=self.colors['fg'])
        title_label.pack(pady=(0, 20))
        
        # Get test history
        history = self.db.get_test_history(20)  # Get last 20 tests
        
        if not history:
            no_data_label = tk.Label(main_frame, text="No test history found.",
                                    font=('Arial', 12),
                                    bg=self.colors['bg'], fg=self.colors['fg'])
            no_data_label.pack(pady=50)
        else:
            # Create frame for treeview and scrollbar
            tree_frame = tk.Frame(main_frame, bg=self.colors['bg'])
            tree_frame.pack(fill='both', expand=True)
            
            # Create treeview
            columns = ('Date', 'Test Bank', 'Mode', 'Score', 'Time')
            tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
            
            # Configure columns
            tree.heading('Date', text='Date')
            tree.heading('Test Bank', text='Test Bank')
            tree.heading('Mode', text='Mode')
            tree.heading('Score', text='Score')
            tree.heading('Time', text='Time Taken')
            
            tree.column('Date', width=150)
            tree.column('Test Bank', width=200)
            tree.column('Mode', width=100)
            tree.column('Score', width=150)
            tree.column('Time', width=100)
            
            # Add data
            for session in history:
                date_str = session['started_at'][:16] if session['started_at'] else 'N/A'
                score_str = f"{session['correct_answers']}/{session['total_questions']} ({session['score_percentage']:.1f}%)"
                time_minutes = session['time_taken'] // 60 if session['time_taken'] else 0
                time_seconds = session['time_taken'] % 60 if session['time_taken'] else 0
                time_str = f"{time_minutes:02d}:{time_seconds:02d}"
                
                tree.insert('', 'end', values=(
                    date_str,
                    session['name'],
                    session['mode'].title(),
                    score_str,
                    time_str
                ))
            
            # Add scrollbar
            scrollbar = tk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            tree.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
        
        # Close button
        close_btn = tk.Button(main_frame, text="Close",
                             command=history_window.destroy,
                             bg=self.colors['button_bg'], fg=self.colors['button_fg'],
                             font=('Arial', 10))
        close_btn.pack(pady=20)
    
    def show_statistics(self):
        """Show comprehensive statistics window"""
        stats_window = tk.Toplevel(self.root)
        stats_window.title("Statistics")
        stats_window.geometry("600x500")
        stats_window.configure(bg=self.colors['bg'])
        
        # Main frame
        main_frame = tk.Frame(stats_window, bg=self.colors['bg'])
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_frame, text="Test Statistics", 
                              font=('Arial', 16, 'bold'),
                              bg=self.colors['bg'], fg=self.colors['fg'])
        title_label.pack(pady=(0, 20))
        
        # Get overall statistics
        stats = self.db.get_statistics()
        
        # Overall stats frame
        overall_frame = tk.LabelFrame(main_frame, text="Overall Performance",
                                     bg=self.colors['bg'], fg=self.colors['fg'],
                                     font=('Arial', 12, 'bold'))
        overall_frame.pack(fill='x', pady=10)
        
        # Create stats display
        stats_text = f"Total Tests Taken: {stats['total_tests']}\n"
        stats_text += f"Average Score: {stats['average_score']:.1f}%\n"
        stats_text += f"Best Score: {stats['best_score']:.1f}%\n"
        stats_text += f"Average Time: {stats['average_time_minutes']:.1f} minutes\n"
        stats_text += f"Practice Tests: {stats['practice_tests']}\n"
        stats_text += f"Exam Tests: {stats['exam_tests']}\n"
        
        if stats['improvement_trend'] > 0:
            trend_text = f"Improvement Trend: +{stats['improvement_trend']:.1f}% (Improving!)"
            trend_color = "green"
        elif stats['improvement_trend'] < 0:
            trend_text = f"Improvement Trend: {stats['improvement_trend']:.1f}% (Declining)"
            trend_color = "red"
        else:
            trend_text = "Improvement Trend: Stable"
            trend_color = self.colors['fg']
        
        stats_text += trend_text
        
        stats_label = tk.Label(overall_frame, text=stats_text,
                              font=('Arial', 11),
                              bg=self.colors['bg'], fg=self.colors['fg'],
                              justify='left')
        stats_label.pack(padx=15, pady=10)
        
        # Test bank specific stats if available
        if hasattr(self, 'selected_test_bank') and self.selected_test_bank:
            bank_stats = self.db.get_statistics(self.selected_test_bank['id'])
            
            bank_frame = tk.LabelFrame(main_frame, text=f"Performance in {self.selected_test_bank['name']}",
                                      bg=self.colors['bg'], fg=self.colors['fg'],
                                      font=('Arial', 12, 'bold'))
            bank_frame.pack(fill='x', pady=10)
            
            bank_text = f"Tests in this bank: {bank_stats['total_tests']}\n"
            bank_text += f"Average Score: {bank_stats['average_score']:.1f}%\n"
            bank_text += f"Best Score: {bank_stats['best_score']:.1f}%"
            
            bank_label = tk.Label(bank_frame, text=bank_text,
                                 font=('Arial', 11),
                                 bg=self.colors['bg'], fg=self.colors['fg'],
                                 justify='left')
            bank_label.pack(padx=15, pady=10)
        
        # Close button
        close_btn = tk.Button(main_frame, text="Close",
                             command=stats_window.destroy,
                             bg=self.colors['button_bg'], fg=self.colors['button_fg'],
                             font=('Arial', 10))
        close_btn.pack(pady=20)
    
    def toggle_timer(self):
        """Toggle timer start/stop"""
        if self.timer_running:
            self.stop_manual_timer()
        else:
            self.start_manual_timer()
    
    def start_manual_timer(self):
        """Start manual timer"""
        if not self.timer_running:
            self.timer_running = True
            self.session_start_time = time.time() - self.elapsed_time
            self.timer_button.config(text="Stop Timer")
            self.update_manual_timer()
    
    def stop_manual_timer(self):
        """Stop manual timer"""
        self.timer_running = False
        self.timer_button.config(text="Start Timer")
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
    
    def reset_timer(self):
        """Reset timer to zero"""
        self.stop_manual_timer()
        self.elapsed_time = 0
        self.timer_label.config(text="00:00")
    
    def update_manual_timer(self):
        """Update manual timer display"""
        if self.timer_running and self.session_start_time:
            self.elapsed_time = time.time() - self.session_start_time
            minutes, seconds = divmod(int(self.elapsed_time), 60)
            time_text = f"{minutes:02d}:{seconds:02d}"
            self.timer_label.config(text=time_text)
            self.timer_job = self.root.after(1000, self.update_manual_timer)
    
    def on_mode_change(self):
        """Handle test mode change"""
        if hasattr(self, 'timer_settings_frame'):
            if self.mode_var.get() == "exam":
                self.timer_settings_frame.pack(anchor=tk.W, pady=5)
            else:
                self.timer_settings_frame.pack_forget()
    
    def clear_feedback(self):
        """Clear answer feedback"""
        if hasattr(self, 'feedback_label'):
            self.feedback_label.config(text="")
        if hasattr(self, 'explanation_label'):
            self.explanation_label.config(text="")
    
    def restore_user_answer(self):
        """Restore previously selected answer for current question"""
        if not hasattr(self, 'selected_answers') or not self.current_questions:
            return
        
        question = self.current_questions[self.current_question_index]
        question_id = question['id']
        
        if question_id in self.selected_answers:
            selected_ids = self.selected_answers[question_id]
            
            # Restore selections based on question type
            if question['question_type'] == 'multiple_choice':
                if hasattr(self, 'answer_var') and selected_ids:
                    # Find the option order for the selected ID
                    for i, option in enumerate(question['options']):
                        if option['id'] == selected_ids[0]:  # First (and only) selection
                            self.answer_var.set(str(option['id']))
                            break
            else:  # select_all
                if hasattr(self, 'answer_vars'):
                    for option_id, var in self.answer_vars:
                        if option_id in selected_ids:
                            var.set(True)
                        else:
                            var.set(False)
        
        # Show previous feedback if in practice mode and question was answered
        if self.test_mode == "practice" and question_id in self.selected_answers:
            selected_ids = self.selected_answers[question_id]
            is_correct = self.is_answer_correct(question_id)
            correct_ids = [opt['id'] for opt in question['options'] if opt.get('is_correct', False)]
            self.show_answer_feedback(is_correct, correct_ids, question)
    
    def export_test_results_to_txt(self, session_id, file_name=None):
        """Export test results to a txt file in raw_files folder"""
        try:
            import os
            from datetime import datetime
            
            # Get test session data
            session = self.db.get_test_session(session_id)
            if not session:
                messagebox.showerror("Error", "Test session not found")
                return
            
            # Get questions and answers for this session
            questions = self.db.get_session_questions(session_id)
            
            # Create filename if not provided
            if not file_name:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_name = f"test_results_{session_id}_{timestamp}.txt"
            
            # Ensure raw_files directory exists
            raw_files_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "raw_files")
            os.makedirs(raw_files_dir, exist_ok=True)
            
            file_path = os.path.join(raw_files_dir, file_name)
            
            # Generate content
            content = self._generate_test_results_content(session, questions)
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            messagebox.showinfo("Export Successful", f"Test results exported to:\n{file_path}")
            return file_path
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export test results: {str(e)}")
            return None
    
    def _generate_test_results_content(self, session, questions):
        """Generate formatted content for test results export"""
        from datetime import datetime
        
        content = []
        content.append("TEST ENGINE RESULTS")
        content.append("=" * 50)
        content.append("")
        
        # Session info
        content.append(f"Test Date: {session.get('start_time', 'Unknown')}")
        content.append(f"Test Bank: {session.get('test_bank_name', 'Unknown')}")
        content.append(f"Mode: {session.get('mode', 'Unknown')}")
        content.append(f"Session ID: {session.get('id', 'Unknown')}")
        content.append("")
        
        # Summary
        content.append("=" * 50)
        content.append("TEST SUMMARY")
        content.append("=" * 50)
        
        total_questions = len(questions)
        correct_count = sum(1 for q in questions if q.get('is_correct', False))
        score_percentage = (correct_count / total_questions * 100) if total_questions > 0 else 0
        
        content.append(f"Total Questions: {total_questions}")
        content.append(f"Correct Answers: {correct_count}")
        content.append(f"Incorrect Answers: {total_questions - correct_count}")
        content.append(f"Score: {score_percentage:.1f}%")
        content.append(f"Result: {'PASSED' if score_percentage >= 70 else 'FAILED'}")
        content.append("")
        
        # Question breakdown
        content.append("=" * 50)
        content.append("QUESTION BREAKDOWN")
        content.append("=" * 50)
        content.append("")
        
        for i, question in enumerate(questions, 1):
            content.append(f"Question {i}: {question.get('text', 'Unknown question')}")
            content.append(f"Your Answer: {question.get('selected_answer', 'Not answered')}")
            content.append(f"Correct Answer: {question.get('correct_answer', 'Unknown')}")
            content.append(f"Status: {'CORRECT' if question.get('is_correct', False) else 'INCORRECT'}")
            content.append("")
        
        # Footer
        content.append("=" * 50)
        content.append(f"Generated by: Test Engine v1.0")
        content.append(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return "\n".join(content)
    
    def show_settings_dialog(self):
        """Show settings dialog for Ollama model configuration"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Settings")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"500x400+{x}+{y}")
        
        # Main frame
        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Title
        ttk.Label(main_frame, text="Ollama Model Settings", font=('Arial', 14, 'bold')).pack(pady=(0, 20))
        
        # Current model display
        current_frame = ttk.LabelFrame(main_frame, text="Current Default Model")
        current_frame.pack(fill=tk.X, pady=(0, 20))
        
        current_model = self.db.get_setting('ollama_default_model', 'mistral:latest')
        current_label = ttk.Label(current_frame, text=f"Default Model: {current_model}", font=('Arial', 10, 'bold'))
        current_label.pack(pady=10)
        
        # Available models frame
        models_frame = ttk.LabelFrame(main_frame, text="Available Models")
        models_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # Refresh button
        refresh_frame = ttk.Frame(models_frame)
        refresh_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(refresh_frame, text="Refresh Models", command=lambda: self.refresh_ollama_models(models_listbox, status_label)).pack(side=tk.LEFT)
        
        status_label = ttk.Label(refresh_frame, text="Click 'Refresh Models' to load available models")
        status_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # Models listbox with scrollbar
        listbox_frame = ttk.Frame(models_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        models_listbox = tk.Listbox(listbox_frame, selectmode=tk.SINGLE)
        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL, command=models_listbox.yview)
        models_listbox.configure(yscrollcommand=scrollbar.set)
        
        models_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X, pady=(10, 0))
        
        def set_default_model():
            selection = models_listbox.curselection()
            if selection:
                selected_model = models_listbox.get(selection[0])
                self.db.set_setting('ollama_default_model', selected_model)
                current_label.config(text=f"Default Model: {selected_model}")
                self.logger.info(f"Default Ollama model changed to: {selected_model}")
                messagebox.showinfo("Success", f"Default model set to: {selected_model}")
            else:
                messagebox.showwarning("No Selection", "Please select a model from the list.")
        
        ttk.Button(buttons_frame, text="Set as Default", command=set_default_model).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(buttons_frame, text="Close", command=dialog.destroy).pack(side=tk.RIGHT)
        
        # Load models on dialog open
        self.refresh_ollama_models(models_listbox, status_label)
    
    def refresh_ollama_models(self, listbox, status_label):
        """Refresh the list of available Ollama models"""
        try:
            status_label.config(text="Loading models...")
            listbox.delete(0, tk.END)
            
            # Run ollama list command
            import subprocess
            result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                models = []
                
                # Parse the output (skip header line)
                for line in lines[1:]:  # Skip the header
                    if line.strip():
                        # Extract model name (first column)
                        model_name = line.split()[0]
                        if model_name and ':' in model_name:
                            models.append(model_name)
                
                if models:
                    for model in models:
                        listbox.insert(tk.END, model)
                    status_label.config(text=f"Found {len(models)} models")
                    self.logger.info(f"Loaded {len(models)} Ollama models")
                else:
                    status_label.config(text="No models found")
                    self.logger.warning("No Ollama models found")
            else:
                status_label.config(text="Error: Could not connect to Ollama")
                self.logger.error(f"Ollama list command failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            status_label.config(text="Error: Ollama command timed out")
            self.logger.error("Ollama list command timed out")
        except FileNotFoundError:
            status_label.config(text="Error: Ollama not found")
            self.logger.error("Ollama executable not found")
        except Exception as e:
            status_label.config(text=f"Error: {str(e)}")
            self.logger.error(f"Error refreshing Ollama models: {str(e)}")
    
    def on_window_close(self):
        """Handle window close event - grade test if in progress"""
        if self.test_in_progress and self.current_session_id:
            self.handle_test_exit()
        else:
            self.root.quit()
    
    def handle_test_exit(self):
        """Handle test exit with grading and incomplete question detection"""
        # Check for incomplete questions
        total_questions = len(self.current_questions)
        answered_questions = len(self.selected_answers)
        incomplete_count = total_questions - answered_questions
        
        if incomplete_count > 0:
            # Show incomplete questions warning
            response = messagebox.askyesnocancel(
                "Incomplete Test",
                f"You have {incomplete_count} unanswered question(s).\n\n"
                f"• Choose 'Yes' to finish the test now (unanswered questions will be marked incorrect)\n"
                f"• Choose 'No' to continue the test\n"
                f"• Choose 'Cancel' to stay in the test",
                icon="warning"
            )
            
            if response is True:  # Yes - finish test
                self.finish_test_with_grading()
            elif response is False:  # No - continue test
                return  # Stay in test
            else:  # Cancel - stay in test
                return
        else:
            # All questions answered, confirm exit
            response = messagebox.askyesno(
                "Finish Test",
                "All questions have been answered. Do you want to finish the test and see your results?",
                icon="question"
            )
            
            if response:
                self.finish_test_with_grading()
            else:
                return  # Stay in test
    
    def ensure_directories_exist(self):
        """Create necessary directories if they don't exist"""
        directories = [
            'raw_files',
            'Docs'
        ]
        
        for directory in directories:
            if not os.path.exists(directory):
                try:
                    os.makedirs(directory, exist_ok=True)
                    print(f"Created directory: {directory}")
                except Exception as e:
                    print(f"Warning: Could not create directory {directory}: {str(e)}")
        
        # Create sample_questions.txt if it doesn't exist
        sample_file = os.path.join('raw_files', 'sample_questions.txt')
        if not os.path.exists(sample_file):
            try:
                with open(sample_file, 'w', encoding='utf-8') as f:
                    f.write("# Sample Questions File\n")
                    f.write("# Add your questions here in the supported format\n")
                    f.write("# This file serves as a template for importing questions\n")
                print(f"Created sample file: {sample_file}")
            except Exception as e:
                print(f"Warning: Could not create sample file: {str(e)}")
    
    def run(self):
        """Start the application"""
        try:
            self.root.mainloop()
        except Exception as e:
            messagebox.showerror("Application Error", f"An unexpected error occurred: {str(e)}")

if __name__ == "__main__":
    try:
        app = TestEngineApp()
        app.run()
    except Exception as e:
        print(f"Failed to start application: {e}")
        input("Press Enter to exit...")