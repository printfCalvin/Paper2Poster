from utils.logo_utils import LogoManager
import re

paper_content = "Jeremy Chen University of Waterloo"
institution = LogoManager().extract_first_author_institution(paper_content)
print(institution)

institution_patterns = [
    r"(?:University of|University) [\w\s]+",
    r"[\w\s]+ University",
    r"[\w\s]+ Institute of Technology",
    r"[\w\s]+ Institute",
    r"MIT|CMU|UCLA|UCSD|NYU|ETH|EPFL|Stanford|Berkeley|Harvard|Princeton|Oxford|Cambridge",
    r"Google Research|DeepMind|Microsoft Research|Facebook AI Research|OpenAI|NVIDIA Research",
    r"Max Planck Institute",
    r"[\w\s]+ College",
    r"[\w\s]+ Research",
    r"[\w\s]+ Lab",
    r"[\w\s]+ Laboratory"
]

all_pattern = '|'.join(f'({p})' for p in institution_patterns)
all_matches = []
for pattern_idx, pattern in enumerate(institution_patterns):
    for match in re.finditer(pattern, paper_content, re.IGNORECASE):
        matched_text = match.group()
        if matched_text and len(matched_text.strip()) > 5:
            all_matches.append((match.start(), matched_text.strip(), pattern_idx))
print(all_matches)