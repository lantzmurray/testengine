import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Any, Optional

class TestEngineDB:
    def __init__(self, db_path: str = "data/test_engine.db"):
        """Initialize database connection and create tables"""
        try:
            self.db_path = db_path
            self.ensure_db_directory()
            self.init_database()
        except Exception as e:
            raise Exception(f"Failed to initialize database: {str(e)}")
    
    def ensure_db_directory(self):
        """Ensure the database directory exists"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
    
    def get_connection(self):
        """Get database connection with error handling"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception as e:
            raise Exception(f"Failed to connect to database: {str(e)}")
    
    def init_database(self):
        """Initialize database with required tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Test banks table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS test_banks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Questions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_bank_id INTEGER NOT NULL,
                    question_text TEXT NOT NULL,
                    question_type TEXT NOT NULL CHECK (question_type IN ('multiple_choice', 'select_all')),
                    explanation TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (test_bank_id) REFERENCES test_banks (id) ON DELETE CASCADE
                )
            ''')
            
            # Answer options table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS answer_options (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER NOT NULL,
                    option_text TEXT NOT NULL,
                    is_correct BOOLEAN NOT NULL DEFAULT 0,
                    option_order INTEGER NOT NULL,
                    FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE
                )
            ''')
            
            # Test sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS test_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_bank_id INTEGER NOT NULL,
                    session_name TEXT,
                    mode TEXT NOT NULL CHECK (mode IN ('exam', 'practice')),
                    time_limit INTEGER, -- in minutes
                    start_question INTEGER DEFAULT 1,
                    end_question INTEGER,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    total_questions INTEGER,
                    correct_answers INTEGER DEFAULT 0,
                    score_percentage REAL,
                    time_taken INTEGER, -- in seconds
                    FOREIGN KEY (test_bank_id) REFERENCES test_banks (id)
                )
            ''')
            
            # User answers table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    question_id INTEGER NOT NULL,
                    selected_options TEXT, -- JSON array of selected option IDs
                    is_correct BOOLEAN,
                    time_spent INTEGER, -- in seconds
                    answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES test_sessions (id) ON DELETE CASCADE,
                    FOREIGN KEY (question_id) REFERENCES questions (id)
                )
            ''')
            
            # Settings table for app preferences
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    setting_key TEXT NOT NULL UNIQUE,
                    setting_value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Insert default settings
            cursor.execute('''
                INSERT OR IGNORE INTO settings (setting_key, setting_value) 
                VALUES ('theme', 'light')
            ''')
            
            conn.commit()
    
    def create_test_bank(self, name: str, description: str = "") -> int:
        """Create a new test bank with error handling"""
        if not name or not name.strip():
            raise ValueError("Test bank name cannot be empty")
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO test_banks (name, description) VALUES (?, ?)",
                    (name.strip(), description.strip())
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"A test bank with the name '{name}' already exists")
            else:
                raise Exception(f"Database integrity error: {str(e)}")
        except Exception as e:
            raise Exception(f"Failed to create test bank: {str(e)}")
    
    def get_test_banks(self) -> List[Dict[str, Any]]:
        """Get all test banks"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM test_banks ORDER BY name")
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def rename_test_bank(self, old_name: str, new_name: str) -> bool:
        """Rename a test bank"""
        if not new_name or not new_name.strip():
            raise ValueError("New test bank name cannot be empty")
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if old name exists
                cursor.execute("SELECT id FROM test_banks WHERE name = ?", (old_name,))
                if not cursor.fetchone():
                    raise ValueError(f"Test bank '{old_name}' not found")
                
                # Check if new name already exists
                cursor.execute("SELECT id FROM test_banks WHERE name = ?", (new_name.strip(),))
                if cursor.fetchone():
                    raise ValueError(f"A test bank with the name '{new_name}' already exists")
                
                # Rename the test bank
                cursor.execute(
                    "UPDATE test_banks SET name = ?, updated_at = ? WHERE name = ?",
                    (new_name.strip(), datetime.now(), old_name)
                )
                
                conn.commit()
                return True
                
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"A test bank with the name '{new_name}' already exists")
            else:
                raise Exception(f"Database integrity error: {str(e)}")
        except Exception as e:
            if "not found" in str(e) or "already exists" in str(e):
                raise e
            else:
                raise Exception(f"Failed to rename test bank: {str(e)}")
    
    def delete_test_bank(self, test_bank_id: int) -> bool:
        """Delete a test bank and all its questions"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                # Delete answer options first (foreign key constraint)
                cursor.execute('''
                    DELETE FROM answer_options 
                    WHERE question_id IN (
                        SELECT id FROM questions WHERE test_bank_id = ?
                    )
                ''', (test_bank_id,))
                
                # Delete user answers
                cursor.execute('''
                    DELETE FROM user_answers 
                    WHERE question_id IN (
                        SELECT id FROM questions WHERE test_bank_id = ?
                    )
                ''', (test_bank_id,))
                
                # Delete test sessions
                cursor.execute('DELETE FROM test_sessions WHERE test_bank_id = ?', (test_bank_id,))
                
                # Delete questions
                cursor.execute('DELETE FROM questions WHERE test_bank_id = ?', (test_bank_id,))
                
                # Delete test bank
                cursor.execute('DELETE FROM test_banks WHERE id = ?', (test_bank_id,))
                
                conn.commit()
                return True
            except Exception as e:
                conn.rollback()
                raise e
    
    def add_question(self, test_bank_id: int, question_text: str, 
                    question_type: str, explanation: str = "") -> int:
        """Add a question to a test bank"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO questions (test_bank_id, question_text, question_type, explanation) VALUES (?, ?, ?, ?)",
                (test_bank_id, question_text, question_type, explanation)
            )
            return cursor.lastrowid
    
    def add_answer_option(self, question_id: int, option_text: str, 
                         is_correct: bool, option_order: int) -> int:
        """Add an answer option to a question"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO answer_options (question_id, option_text, is_correct, option_order) VALUES (?, ?, ?, ?)",
                (question_id, option_text, is_correct, option_order)
            )
            return cursor.lastrowid
    
    def get_questions(self, test_bank_id: int, start_question: int = 1, 
                     end_question: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get questions from a test bank with optional range"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if end_question:
                cursor.execute(
                    """SELECT q.*, GROUP_CONCAT(ao.id || '|' || ao.option_text || '|' || ao.is_correct || '|' || ao.option_order, ';') as options
                       FROM questions q 
                       LEFT JOIN answer_options ao ON q.id = ao.question_id 
                       WHERE q.test_bank_id = ? 
                       GROUP BY q.id
                       ORDER BY q.id 
                       LIMIT ? OFFSET ?""",
                    (test_bank_id, end_question - start_question + 1, start_question - 1)
                )
            else:
                cursor.execute(
                    """SELECT q.*, GROUP_CONCAT(ao.id || '|' || ao.option_text || '|' || ao.is_correct || '|' || ao.option_order, ';') as options
                       FROM questions q 
                       LEFT JOIN answer_options ao ON q.id = ao.question_id 
                       WHERE q.test_bank_id = ? 
                       GROUP BY q.id
                       ORDER BY q.id""",
                    (test_bank_id,)
                )
            
            columns = [desc[0] for desc in cursor.description]
            questions = []
            
            for row in cursor.fetchall():
                question = dict(zip(columns, row))
                
                # Parse options
                if question['options']:
                    options = []
                    for option_str in question['options'].split(';'):
                        if option_str:
                            parts = option_str.split('|')
                            if len(parts) == 4:
                                options.append({
                                    'id': int(parts[0]),
                                    'text': parts[1],
                                    'is_correct': bool(int(parts[2])),
                                    'order': int(parts[3])
                                })
                    question['options'] = sorted(options, key=lambda x: x['order'])
                else:
                    question['options'] = []
                
                questions.append(question)
            
            return questions
    
    def create_test_session(self, test_bank_id: int, mode: str, time_limit: Optional[int] = None,
                           start_question: int = 1, end_question: Optional[int] = None,
                           session_name: str = "") -> int:
        """Create a new test session"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get total questions count
            if end_question:
                total_questions = end_question - start_question + 1
            else:
                cursor.execute("SELECT COUNT(*) FROM questions WHERE test_bank_id = ?", (test_bank_id,))
                total_questions = cursor.fetchone()[0] - start_question + 1
            
            cursor.execute(
                """INSERT INTO test_sessions 
                   (test_bank_id, session_name, mode, time_limit, start_question, end_question, total_questions, started_at) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (test_bank_id, session_name, mode, time_limit, start_question, end_question, total_questions, datetime.now())
            )
            return cursor.lastrowid
    
    def save_user_answer(self, session_id: int, question_id: int, 
                        selected_options: List[int], is_correct: bool, time_spent: int):
        """Save user's answer for a question with enhanced validation"""
        import json
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Delete any existing answer for this question in this session
            cursor.execute(
                "DELETE FROM user_answers WHERE session_id = ? AND question_id = ?",
                (session_id, question_id)
            )
            
            # Verify correctness by checking against correct options
            cursor.execute(
                "SELECT id FROM answer_options WHERE question_id = ? AND is_correct = 1",
                (question_id,)
            )
            correct_option_ids = {row[0] for row in cursor.fetchall()}
            verified_correct = set(selected_options) == correct_option_ids
            
            cursor.execute(
                "INSERT INTO user_answers (session_id, question_id, selected_options, is_correct, time_spent) VALUES (?, ?, ?, ?, ?)",
                (session_id, question_id, json.dumps(selected_options), verified_correct, time_spent)
            )
    
    def complete_test_session(self, session_id: int, correct_answers: int, time_taken: int):
        """Mark test session as completed and save results with enhanced tracking"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get total questions for this session
            cursor.execute("SELECT total_questions FROM test_sessions WHERE id = ?", (session_id,))
            total_questions = cursor.fetchone()[0]
            
            score_percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
            
            # Calculate additional statistics from user answers
            cursor.execute("""
                SELECT COUNT(*) as answered_questions,
                       SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as verified_correct
                FROM user_answers 
                WHERE session_id = ?
            """, (session_id,))
            
            stats = cursor.fetchone()
            answered_questions = stats[0] if stats else 0
            verified_correct = stats[1] if stats else correct_answers
            
            cursor.execute(
                """UPDATE test_sessions 
                   SET completed_at = ?, correct_answers = ?, score_percentage = ?, time_taken = ?
                   WHERE id = ?""",
                (datetime.now(), verified_correct, score_percentage, time_taken, session_id)
            )
    
    def get_test_results(self, session_id: int) -> Dict[str, Any]:
        """Get comprehensive test results for a session"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT ts.*, tb.name as test_bank_name 
                   FROM test_sessions ts 
                   JOIN test_banks tb ON ts.test_bank_id = tb.id 
                   WHERE ts.id = ?""",
                (session_id,)
            )
            columns = [desc[0] for desc in cursor.description]
            result = cursor.fetchone()
            
            if not result:
                return None
                
            session_data = dict(zip(columns, result))
            
            # Get detailed answer statistics
            cursor.execute("""
                SELECT COUNT(*) as total_answered,
                       SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct_count,
                       AVG(time_spent) as avg_time_per_question
                FROM user_answers 
                WHERE session_id = ?
            """, (session_id,))
            
            stats = cursor.fetchone()
            if stats:
                session_data['total_answered'] = stats[0]
                session_data['verified_correct_answers'] = stats[1]
                session_data['avg_time_per_question'] = round(stats[2], 1) if stats[2] else 0
            
            return session_data
    
    def get_setting(self, key: str) -> Optional[str]:
        """Get a setting value"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT setting_value FROM settings WHERE setting_key = ?", (key,))
            result = cursor.fetchone()
            return result[0] if result else None
    
    def set_setting(self, key: str, value: str):
        """Set a setting value"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO settings (setting_key, setting_value, updated_at) VALUES (?, ?, ?)",
                (key, value, datetime.now())
            )
    
    def get_test_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent test history with detailed statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ts.id, tb.name, ts.mode, ts.started_at, ts.completed_at, 
                       ts.score_percentage, ts.total_questions, ts.correct_answers,
                       ts.time_taken
                FROM test_sessions ts
                JOIN test_banks tb ON ts.test_bank_id = tb.id
                WHERE ts.completed_at IS NOT NULL
                ORDER BY ts.started_at DESC
                LIMIT ?
            """, (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def get_statistics(self, test_bank_id: Optional[int] = None) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Base query conditions
            where_clause = "WHERE ts.completed_at IS NOT NULL"
            params = []
            
            if test_bank_id:
                where_clause += " AND ts.test_bank_id = ?"
                params.append(test_bank_id)
            
            # Total tests taken
            cursor.execute(f"SELECT COUNT(*) FROM test_sessions ts {where_clause}", params)
            total_tests = cursor.fetchone()[0]
            
            # Average score
            cursor.execute(f"SELECT AVG(ts.score_percentage) FROM test_sessions ts {where_clause}", params)
            avg_score = cursor.fetchone()[0] or 0
            
            # Best score
            cursor.execute(f"SELECT MAX(ts.score_percentage) FROM test_sessions ts {where_clause}", params)
            best_score = cursor.fetchone()[0] or 0
            
            # Average time taken
            cursor.execute(f"SELECT AVG(ts.time_taken) FROM test_sessions ts {where_clause} AND ts.time_taken IS NOT NULL", params)
            avg_time = cursor.fetchone()[0] or 0
            
            # Tests by mode
            cursor.execute(f"SELECT ts.mode, COUNT(*) FROM test_sessions ts {where_clause} GROUP BY ts.mode", params)
            mode_stats = dict(cursor.fetchall())
            
            # Recent improvement trend (last 5 vs previous 5)
            cursor.execute(f"""
                SELECT ts.score_percentage FROM test_sessions ts {where_clause}
                ORDER BY ts.started_at DESC LIMIT 10
            """, params)
            recent_scores = [row[0] for row in cursor.fetchall()]
            
            improvement_trend = 0
            if len(recent_scores) >= 6:
                recent_avg = sum(recent_scores[:5]) / 5
                previous_avg = sum(recent_scores[5:10]) / 5
                improvement_trend = recent_avg - previous_avg
            
            return {
                'total_tests': total_tests,
                'average_score': round(avg_score, 1),
                'best_score': round(best_score, 1),
                'average_time_minutes': round(avg_time / 60, 1) if avg_time else 0,
                'practice_tests': mode_stats.get('practice', 0),
                'exam_tests': mode_stats.get('exam', 0),
                'improvement_trend': round(improvement_trend, 1)
            }