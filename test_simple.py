from src.pipeline.parser import VacancyParser
import re

parser = VacancyParser()
message = "🔥 Senior Python Developer @ Tech Corp\nWe are looking for an experienced Python developer to join our team!\nLocation: Remote / San Francisco\nSalary: $120k-$150k per year\nRequirements: 5+ years of experience with Python, Django, and AWS.\nApply now!"

# Debug the text cleaning
cleaned_text = parser._clean_text(message)
print(f'Original message: {repr(message)}')
print(f'Cleaned text: {repr(cleaned_text)}')

# Test title extraction on cleaned text
title = parser._extract_title(cleaned_text)
print(f'Title from cleaned: {repr(title)}')

# Test on original text
title_original = parser._extract_title(message)
print(f'Title from original: {repr(title_original)}')

# Test the full parsing
parsed = parser.parse_telegram_message(message)
print(f'\nFinal parsed:')
print(f'Title: {parsed.title}')
print(f'Company: {parsed.company}')
print(f'Location: {parsed.location}')
print(f'Salary: {parsed.salary_min}-{parsed.salary_max}')