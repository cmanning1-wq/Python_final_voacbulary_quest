# Chance Manning
# CIS 117 - Python Programming
# Final Project - Vocabulary Quest
# 12/9/2026
# This program allows a user to learn 10 words in any language on any topic they choose. Then, 
# it gives them an interactive quiz, and saves their score to and SQL database. The program is ran through a GUI.

import json
import sqlite3
from google import genai
from importlib.metadata import version
from getpass import getpass
from google.genai import types
from tkinter import *
import os
from dotenv import load_dotenv

# Initializing the API key
load_dotenv()
client = genai.Client(api_key=os.getenv("API_KEY"))

class Window:

    def __init__(self):
        """Initializes the GUI and sets up attributes for the program."""
        self.window = Tk()
        self.window.title("Vocabulary Quest")
        self.my_label = Label(self.window, text="Choose a language to learn: ")
        self.my_label.grid(row=1, column=0, sticky=W)
        self.text_entry = Entry(self.window, width=20)
        self.text_entry.grid(row=2, column=0, sticky=W)
        Button(self.window, text="SUBMIT", width=6, command=self.handle_click).grid(row=3, column=0, sticky=W)
        self.output = Text(self.window, width=75, height=6, wrap=WORD)
        self.output.grid(row=5, column=0, columnspan=2, sticky=W)

        self.step = "language"
        self.language = ""
        self.topic = ""
        self.vocab_list = ""
        self.quiz_questions = []
        self.question_index = 0
        self.total_correct = 0

        self.window.mainloop()

    def handle_click(self):
        """The main logic of the code which asks AI to generate the quiz and vocab questions."""
        user_input = self.text_entry.get().strip()
        self.text_entry.delete(0, END)

        if (self.step == "language"):
            self.language = user_input
            self.my_label.config(text="Choose a topic: ")
            self.step = "topic"
        elif (self.step == "topic"):
            self.topic = user_input
            self.output.delete(1.0, END)
            self.output.insert(END, "Creating vocabulary words and quiz")
            self.window.update()

            # Generates the voacbulary words
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=f"""
                        Will you please generate 10 vocabulary words related to {self.topic} in {self.language}? 
                        In your response, please display the word in the selected language, its English translation, 
                        a sentence using the word in its native language, and the English translation of the sentence.
                        """,
            )
            self.vocab_list = response.text

            quiz_prompt = f"""
                    Will you please make a quiz based on the vocabulary words in this response: {self.vocab_list}. 
                    
                    Please include at least 5 questions.

                    These questions may ask users to select the correct translation of the word, identify the word that completes the sentence, or
                    match a word with its meaning. The response must be returned as a JSON list of objects only.

                    Each object must have these keys:

                    "question": the question text
                    "options": a list of 4 strings that consist of 1 correct answer and 3 answers that are wrong, but are still possible
                    "answer": Either the letter "A", "B", "C", or "D", just like on a multiple choice quiz.
                    """

            # Creating the quiz with Gemini
            quiz_response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=quiz_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                ),
            )

            # Loads and formats the questions and responses and calculates the total questions correct
            self.quiz_questions = json.loads(quiz_response.text)

            self.output.delete(1.0, END)
            self.output.insert(END, self.vocab_list)
            self.output.insert(
                END, self.quiz_questions[0]["question"] + "\n"
            )
            self.output.insert(
                END, str(self.quiz_questions[0]["options"]) + "\n"
            )

            self.my_label.config(text="Enter answer (A, B, C, or D): ")
            self.step = "quiz"
        elif (self.step == "quiz"):
            answer = user_input.upper()
            correct = self.quiz_questions[self.question_index]["answer"]

            if (answer == correct):
                self.output.insert(END, "Correct!" + "\n")
                self.total_correct += 1
            else:
                self.output.insert(END, f"The answer was {correct}." + "\n")

            self.question_index += 1

            if (self.question_index < len(self.quiz_questions)):
                self.output.insert(
                    END, self.quiz_questions[self.question_index]["question"] + "\n"
                )
                self.output.insert(
                    END, str(self.quiz_questions[self.question_index]["options"]) + "\n"
                )
            else:
                score_text = (
                    f"{self.total_correct} out of {len(self.quiz_questions)}" + "\n"
                )
                self.output.insert(END, f"{score_text}")

                # Saves the scores to the SQL database
                database = sqlite3.connect("results.db")
                cursor = database.cursor()

                cursor.execute("create table if not exists results (language text, topic text, vocab_words text, quiz_score text);")
                cursor.execute("insert into results VALUES (?, ?, ?, ?);", (self.language, self.topic, self.vocab_list, score_text),)
                database.commit()

                saved_rows = cursor.execute("SELECT * FROM results").fetchall()
                database.close()

                self.output.insert(END, f"Saved Database Records:{saved_rows}\n")

                for row in saved_rows:
                    self.output.insert(END, f"Language: {row[0]}\n")
                    self.output.insert(END, f"Topic: {row[1]}\n")
                    self.output.insert(END, f"Score: {row[3].strip()}\n")
                    self.output.insert(END, f"Vocabulary:\n{row[2]}\n")
                    self.output.insert(END, "-" * 40 + "\n\n")

                self.my_label.config(text="Finished!")
                self.step = "finished"

if __name__ == "__main__":
    # Executes the code
    main_window = Window()