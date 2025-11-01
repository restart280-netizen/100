"""Keyword classification module for job roles and skills extraction."""

import re
from typing import List, Dict, Optional, Set
from collections import Counter


class KeywordClassifier:
    """Classifies job roles and extracts skills from vacancy text."""
    
    def __init__(self):
        # Role categories with associated keywords
        self.role_categories = {
            'Engineering': {
                'keywords': [
                    'engineer', 'developer', 'programmer', 'software', 'coding',
                    'backend', 'frontend', 'fullstack', 'full-stack', 'devops',
                    'sre', 'qa', 'testing', 'architect', 'technical'
                ],
                'skills': [
                    'python', 'java', 'javascript', 'typescript', 'react', 'angular',
                    'vue', 'node', 'django', 'flask', 'spring', '.net', 'php',
                    'ruby', 'go', 'rust', 'c++', 'c#', 'scala', 'kotlin',
                    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
                    'jenkins', 'gitlab', 'ci/cd', 'microservices', 'apis',
                    'sql', 'nosql', 'mongodb', 'postgresql', 'mysql', 'redis',
                    'elasticsearch', 'kafka', 'rabbitmq'
                ]
            },
            'Data Science': {
                'keywords': [
                    'data scientist', 'analyst', 'machine learning', 'ml', 'ai',
                    'artificial intelligence', 'deep learning', 'statistics',
                    'analytics', 'bi', 'business intelligence', 'research'
                ],
                'skills': [
                    'python', 'r', 'sql', 'pandas', 'numpy', 'scikit-learn',
                    'tensorflow', 'pytorch', 'keras', 'jupyter', 'spark',
                    'hadoop', 'tableau', 'power bi', 'excel', 'statistics',
                    'algorithms', 'data mining', 'nlp', 'computer vision'
                ]
            },
            'Product Management': {
                'keywords': [
                    'product manager', 'product owner', 'product marketing',
                    'product strategy', 'roadmap', 'agile', 'scrum'
                ],
                'skills': [
                    'agile', 'scrum', 'kanban', 'jira', 'confluence',
                    'analytics', 'user research', 'a/b testing', 'roadmapping',
                    'stakeholder management', 'market research', 'competitive analysis'
                ]
            },
            'Design': {
                'keywords': [
                    'designer', 'ux', 'ui', 'user experience', 'user interface',
                    'graphic designer', 'product designer', 'visual designer'
                ],
                'skills': [
                    'figma', 'sketch', 'adobe creative suite', 'photoshop',
                    'illustrator', 'xd', 'invision', 'principle', 'framer',
                    'wireframing', 'prototyping', 'user research', 'usability testing'
                ]
            },
            'Marketing': {
                'keywords': [
                    'marketing', 'digital marketing', 'content marketing',
                    'seo', 'sem', 'social media', 'brand marketing', 'growth'
                ],
                'skills': [
                    'seo', 'sem', 'google analytics', 'facebook ads', 'linkedin ads',
                    'content creation', 'copywriting', 'email marketing',
                    'marketing automation', 'hubspot', 'marketo', 'salesforce'
                ]
            },
            'Sales': {
                'keywords': [
                    'sales', 'account manager', 'business development',
                    'sales representative', 'client relations', 'revenue'
                ],
                'skills': [
                    'crm', 'salesforce', 'hubspot', 'negotiation', 'prospecting',
                    'account management', 'business development', 'closing',
                    'pipeline management', 'forecasting'
                ]
            },
            'Operations': {
                'keywords': [
                    'operations', 'coordinator', 'administrator', 'office manager',
                    'hr', 'human resources', 'recruiting', 'logistics'
                ],
                'skills': [
                    'project management', 'ms office', 'google workspace',
                    'process improvement', 'budgeting', 'scheduling', 'compliance',
                    'recruiting', 'onboarding', 'performance management'
                ]
            },
            'Finance': {
                'keywords': [
                    'finance', 'accounting', 'financial analyst', 'controller',
                    'cfo', 'bookkeeping', 'investment', 'banking'
                ],
                'skills': [
                    'accounting', 'financial modeling', 'excel', 'quickbooks',
                    'sap', 'oracle financials', 'budgeting', 'forecasting',
                    'risk management', 'compliance', 'tax preparation'
                ]
            }
        }
        
        # Experience level keywords
        self.experience_levels = {
            'Intern': ['intern', 'internship', 'trainee', 'student'],
            'Entry Level': ['entry level', 'junior', 'graduate', 'fresher', '0-1', '0-2'],
            'Mid Level': ['mid level', 'middle', 'intermediate', '2-5', '3-5'],
            'Senior': ['senior', 'sr', 'lead', '5+', '5-10'],
            'Principal': ['principal', 'staff', 'expert', '10+']
        }
        
        # Employment type keywords
        self.employment_types = {
            'Full-time': ['full-time', 'full time', 'permanent', 'direct hire'],
            'Part-time': ['part-time', 'part time', 'flexible'],
            'Contract': ['contract', 'temporary', 'freelance', 'consultant'],
            'Internship': ['internship', 'intern', 'trainee']
        }
        
        # Common technical skills (expanded)
        self.technical_skills = {
            'Programming Languages': [
                'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go',
                'rust', 'ruby', 'php', 'scala', 'kotlin', 'swift', 'objective-c',
                'perl', 'lua', 'dart', 'elixir', 'haskell', 'clojure', 'f#'
            ],
            'Web Technologies': [
                'html', 'css', 'react', 'angular', 'vue', 'svelte', 'next.js',
                'nuxt', 'node.js', 'express', 'django', 'flask', 'rails', 'laravel',
                'spring', 'asp.net', 'wordpress', 'drupal', 'joomla'
            ],
            'Databases': [
                'sql', 'nosql', 'mysql', 'postgresql', 'mongodb', 'redis',
                'elasticsearch', 'cassandra', 'dynamodb', 'firebase', 'oracle',
                'sql server', 'sqlite', 'neo4j', 'influxdb'
            ],
            'Cloud & DevOps': [
                'aws', 'azure', 'gcp', 'google cloud', 'docker', 'kubernetes',
                'terraform', 'ansible', 'puppet', 'chef', 'jenkins', 'gitlab ci',
                'circleci', 'travis ci', 'vagrant', 'packer', 'helm'
            ],
            'Mobile Development': [
                'ios', 'android', 'react native', 'flutter', 'xamarin',
                'cordova', 'ionic', 'swift', 'kotlin', 'objective-c', 'java'
            ]
        }
        
        # Soft skills
        self.soft_skills = [
            'communication', 'leadership', 'teamwork', 'problem solving',
            'critical thinking', 'creativity', 'adaptability', 'time management',
            'project management', 'analytical thinking', 'attention to detail',
            'collaboration', 'negotiation', 'presentation skills', 'mentoring'
        ]
    
    def classify_role(self, title: str, description: str = "") -> Optional[str]:
        """
        Classify job role into category based on title and description.
        
        Args:
            title: Job title
            description: Job description (optional)
            
        Returns:
            Role category or None if no match found
        """
        if not title:
            return None
        
        text = (title + " " + description).lower()
        category_scores = {}
        
        for category, config in self.role_categories.items():
            score = 0
            
            # Score based on keyword matches
            for keyword in config['keywords']:
                if keyword in text:
                    score += 2  # Keywords are more important
            
            # Bonus for title matches
            for keyword in config['keywords']:
                if keyword in title.lower():
                    score += 3
            
            category_scores[category] = score
        
        # Return category with highest score if score > 0
        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            if category_scores[best_category] > 0:
                return best_category
        
        return None
    
    def extract_skills(self, text: str) -> List[str]:
        """
        Extract skills from job text.
        
        Args:
            text: Job title and/or description
            
        Returns:
            List of found skills
        """
        if not text:
            return []
        
        text = text.lower()
        found_skills = set()
        
        # Extract skills from all categories
        all_skills = set()
        for category_config in self.role_categories.values():
            all_skills.update(category_config['skills'])
        
        # Add technical skills
        for skill_group in self.technical_skills.values():
            all_skills.update(skill_group)
        
        # Add soft skills
        all_skills.update(self.soft_skills)
        
        # Find skills in text
        for skill in all_skills:
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text):
                found_skills.add(skill)
        
        # Handle compound terms and variations
        compound_skills = {
            'machine learning': ['ml', 'machine learning'],
            'artificial intelligence': ['ai', 'artificial intelligence'],
            'user experience': ['ux', 'user experience'],
            'user interface': ['ui', 'user interface'],
            'business intelligence': ['bi', 'business intelligence'],
            'continuous integration': ['ci', 'continuous integration'],
            'continuous deployment': ['cd', 'continuous deployment']
        }
        
        for full_form, variations in compound_skills.items():
            for variation in variations:
                if variation in text:
                    found_skills.add(full_form)
                    break
        
        return sorted(list(found_skills))
    
    def classify_experience_level(self, text: str) -> Optional[str]:
        """
        Classify experience level from text.
        
        Args:
            text: Job text
            
        Returns:
            Experience level or None
        """
        if not text:
            return None
        
        text = text.lower()
        level_scores = {}
        
        for level, keywords in self.experience_levels.items():
            score = sum(1 for keyword in keywords if keyword in text)
            level_scores[level] = score
        
        # Return level with highest score if score > 0
        if level_scores:
            best_level = max(level_scores, key=level_scores.get)
            if level_scores[best_level] > 0:
                return best_level
        
        return None
    
    def classify_employment_type(self, text: str) -> Optional[str]:
        """
        Classify employment type from text.
        
        Args:
            text: Job text
            
        Returns:
            Employment type or None
        """
        if not text:
            return None
        
        text = text.lower()
        type_scores = {}
        
        for emp_type, keywords in self.employment_types.items():
            score = sum(1 for keyword in keywords if keyword in text)
            type_scores[emp_type] = score
        
        # Return type with highest score if score > 0
        if type_scores:
            best_type = max(type_scores, key=type_scores.get)
            if type_scores[best_type] > 0:
                return best_type
        
        return None
    
    def get_skill_categories(self, skills: List[str]) -> Dict[str, List[str]]:
        """
        Categorize skills into technical and soft skills.
        
        Args:
            skills: List of skills
            
        Returns:
            Dictionary with categorized skills
        """
        categorized = {
            'Technical': [],
            'Soft Skills': [],
            'Uncategorized': []
        }
        
        skills_lower = [skill.lower() for skill in skills]
        
        # Check technical skills
        all_technical = set()
        for skill_group in self.technical_skills.values():
            all_technical.update(skill_group)
        
        for skill in skills:
            skill_lower = skill.lower()
            if skill_lower in all_technical:
                categorized['Technical'].append(skill)
            elif skill_lower in [s.lower() for s in self.soft_skills]:
                categorized['Soft Skills'].append(skill)
            else:
                categorized['Uncategorized'].append(skill)
        
        return categorized
    
    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """
        Extract top keywords from text using frequency analysis.
        
        Args:
            text: Text to analyze
            top_n: Number of top keywords to return
            
        Returns:
            List of top keywords
        """
        if not text:
            return []
        
        # Common stop words to exclude
        stop_words = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
            'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'can', 'must', 'shall', 'a', 'an',
            'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she',
            'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my',
            'your', 'his', 'its', 'our', 'their', 'job', 'position', 'role'
        }
        
        # Tokenize and count
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Filter stop words and count frequency
        filtered_words = [word for word in words if word not in stop_words]
        word_counts = Counter(filtered_words)
        
        # Get top keywords
        top_keywords = [word for word, count in word_counts.most_common(top_n)]
        
        return top_keywords