import re
import json
import os
from typing import List, Dict, Any

def sanitize_for_latex(name):
    """Convert any character that is not alphanumeric into underscore for LaTeX compatibility."""
    return re.sub(r'[^0-9a-zA-Z_]+', '_', name)

def initialize_beamer_document(width_cm=120, height_cm=90, theme="default", include_tikz=False):
    """
    Initialize a Beamer document with specified dimensions and theme for a single-page poster.
    Uses beamerposter package for proper poster sizing.
    
    Args:
        width_cm: Width in centimeters (default 120cm for poster)
        height_cm: Height in centimeters (default 90cm for poster) 
        theme: Beamer theme name (default, Madrid, Warsaw, etc.)
        include_tikz: Whether to include tikz and pgfplots packages (only needed for figures/plots)
    """
    tikz_packages = ""
    if include_tikz:
        tikz_packages = "\\usepackage{tikz}\n\\usepackage{pgfplots}\n\\pgfplotsset{compat=1.14}\n"
    
    code = f'''\\documentclass[final]{{beamer}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[T1]{{fontenc}}
\\usepackage{{lmodern}}
\\usepackage[size=custom,width={width_cm},height={height_cm},scale=1.0]{{beamerposter}}
\\usetheme{{{theme}}}
\\usecolortheme{{default}}
\\usepackage{{graphicx}}
\\usepackage{{booktabs}}
\\usepackage{{textcomp}}
\\usepackage{{amssymb}}
{tikz_packages}\\usepackage{{anyfontsize}}

% Custom colors
\\definecolor{{titlecolor}}{{RGB}}{{47, 85, 151}}
\\definecolor{{textcolor}}{{RGB}}{{0, 0, 0}}
\\definecolor{{bgcolor}}{{RGB}}{{255, 255, 255}}

% Remove navigation symbols
\\setbeamertemplate{{navigation symbols}}{{}}

% Column layout for poster
% If you have N columns, choose \\sepwidth and \\colwidth such that
% (N+1)*\\sepwidth + N*\\colwidth = \\paperwidth
\\newlength{{\\sepwidth}}
\\newlength{{\\colwidth}}
\\setlength{{\\sepwidth}}{{0.025\\paperwidth}}
\\setlength{{\\colwidth}}{{0.3\\paperwidth}}

\\newcommand{{\\separatorcolumn}}{{\\begin{{column}}{{\\sepwidth}}\\end{{column}}}}

% Font sizes for poster
\\setbeamerfont{{title}}{{size=\\huge}}
\\setbeamerfont{{author}}{{size=\\Large}}
\\setbeamerfont{{institute}}{{size=\\large}}
\\setbeamerfont{{block title}}{{size=\\Large}}
\\setbeamerfont{{block body}}{{size=\\large}}

% Title, author, institute
\\title{{POSTER_TITLE_PLACEHOLDER}}
\\author{{POSTER_AUTHOR_PLACEHOLDER}}
\\institute{{POSTER_INSTITUTE_PLACEHOLDER}}
\\date{{\\today}}

\\begin{{document}}

% Single frame for entire poster
\\begin{{frame}}[t]
\\begin{{columns}}[t]
\\separatorcolumn

'''
    return code

def generate_beamer_section_code(section_data: Dict[str, Any], section_index: int, start_new_column: bool = False):
    """
    Generate Beamer block code for a section in a single-page poster.
    Compatible with Paper2Poster bullet JSON:
    - section_data 包含 title_blocks / textbox1_blocks / textbox2_blocks
    - 每个 *_blocks 是 list[ {bullet: bool, runs: [{text: str, ...}], ...} ]
    
    Args:
        section_data: Section data dictionary
        section_index: Index of the section
        start_new_column: If True, start a new column (for first section in each column)
    """
    def blocks_to_lines(blocks):
        """把 blocks 转成 list[str]，并标注是否 bullet"""
        lines = []
        for blk in blocks or []:
            text = " ".join([r.get("text","") for r in blk.get("runs", [])]).strip()
            if not text:
                continue
            lines.append({
                "text": text,
                "bullet": bool(blk.get("bullet", False))
            })
        return lines

    # Block title 优先用 title_blocks 的文本，否则用 title_str，否则 Untitled
    if isinstance(section_data.get("title_blocks"), list) and section_data["title_blocks"]:
        block_title = " ".join([r.get("text","") for r in section_data["title_blocks"][0].get("runs", [])]).strip()
    else:
        block_title = section_data.get("title_str") or section_data.get("title", f"Section {section_index + 1}")

    block_title = block_title.replace("{","\\{").replace("}","\\}")  # 简单转义以防标题含花括号
    block_title = block_title.replace("$","\\$").replace("&","\\&").replace("%","\\%")  # Escape LaTeX special chars
    # Replace common Unicode symbols with LaTeX-compatible alternatives
    block_title = block_title.replace("▶", "$\\triangleright$")  # Replace play symbol with LaTeX triangle
    block_title = block_title.replace("→", "$\\rightarrow$")  # Replace arrow
    block_title = block_title.replace("←", "$\\leftarrow$")  # Replace left arrow
    block_title = block_title.replace("•", "$\\bullet$")  # Replace bullet
    block_title = block_title.replace("—", "---")  # Replace em dash
    block_title = block_title.replace("–", "--")  # Replace en dash

    code = f"\n% ===== Section {section_index} =====\n"
    if start_new_column:
        code += f"\\begin{{column}}{{\\colwidth}}\n"
    
    code += f"\\begin{{block}}{{{block_title}}}\n"

    # Combine textbox1 and textbox2 content
    all_lines = []
    for key in ["textbox1_blocks", "textbox2_blocks"]:
        lines = blocks_to_lines(section_data.get(key, []))
        all_lines.extend(lines)

    if all_lines:
        # 如果全是 bullet，就合并成一个 itemize；否则分别处理
        if all(l["bullet"] for l in all_lines):
            code += "\\begin{itemize}\n"
            for l in all_lines:
                # Escape LaTeX special characters in text
                text = l['text'].replace("$","\\$").replace("&","\\&").replace("%","\\%").replace("_","\\_")
                # Replace common Unicode symbols
                text = text.replace("▶", "$\\triangleright$").replace("→", "$\\rightarrow$")
                text = text.replace("←", "$\\leftarrow$").replace("•", "$\\bullet$")
                code += f"    \\item {text}\n"
            code += "\\end{itemize}\n"
        else:
            for l in all_lines:
                text = l['text'].replace("$","\\$").replace("&","\\&").replace("%","\\%").replace("_","\\_")
                # Replace common Unicode symbols
                text = text.replace("▶", "$\\triangleright$").replace("→", "$\\rightarrow$")
                text = text.replace("←", "$\\leftarrow$").replace("•", "$\\bullet$")
                if l["bullet"]:
                    code += f"\\begin{{itemize}}\\item {text}\\end{{itemize}}\n"
                else:
                    code += f"{text}\\\\\n"

    code += "\\end{block}\n"
    
    return code



def generate_beamer_figure_code(figure_data: Dict[str, Any], figure_index: int, include_in_block: bool = True):
    """
    Generate Beamer code for including figures within a block or column.
    
    Args:
        figure_data: Dictionary containing figure information
        figure_index: Index of the figure
        include_in_block: If True, include figure within current block context
    """
    figure_name = sanitize_for_latex(figure_data.get('figure_name', f'figure_{figure_index}'))
    figure_path = figure_data.get('figure_path', '')
    caption = figure_data.get('caption', f'Figure {figure_index + 1}')
    
    # Escape LaTeX special characters in caption
    caption = caption.replace("$","\\$").replace("&","\\&").replace("%","\\%").replace("_","\\_")
    
    # Convert inches to relative width (use linewidth for scaling)
    # Default to 0.8\linewidth if no specific size
    width_spec = "0.8\\linewidth"
    if 'width' in figure_data:
        width_cm = figure_data.get('width', 10) * 2.54
        width_spec = f"{width_cm:.2f}cm"
    
    if include_in_block:
        # Include figure within current block
        code = f'''
\\begin{{figure}}
    \\centering
    \\includegraphics[width={width_spec}]{{{figure_path}}}
    \\caption{{{caption}}}
\\end{{figure}}
'''
    else:
        # Standalone figure block
        code = f'''
\\begin{{column}}{{\\colwidth}}
\\begin{{block}}{{{figure_data.get('title', 'Figure')}}}
    \\begin{{center}}
        \\includegraphics[width={width_spec}]{{{figure_path}}}
    \\end{{center}}
    \\begin{{center}}
        \\small{{\\textbf{{{caption}}}}}
    \\end{{center}}
\\end{{block}}
\\end{{column}}
\\separatorcolumn
'''
    return code

def generate_beamer_poster_code(
    sections: List[Dict[str, Any]],
    figures: List[Dict[str, Any]],
    poster_info: Dict[str, str],
    width_cm: float = 120,
    height_cm: float = 90,
    theme: str = "default",
    output_path: str = "poster.tex"
):
    """
    Generate complete Beamer poster code.
    
    Args:
        sections: List of section dictionaries
        figures: List of figure dictionaries  
        poster_info: Dictionary with title, author, institute
        width_cm: Poster width in centimeters
        height_cm: Poster height in centimeters
        theme: Beamer theme name
        output_path: Output .tex file path
    """
    # Only include tikz/pgfplots if there are figures that might need them
    has_figures = len(figures) > 0
    code = initialize_beamer_document(width_cm, height_cm, theme, include_tikz=has_figures)
    
    # Helper function to safely convert values to strings
    def to_str(value, default=''):
        if value is None:
            return default
        if isinstance(value, list):
            # If it's a list, try to extract text from it (e.g., from title_blocks)
            if len(value) > 0 and isinstance(value[0], dict):
                # Try to extract text from runs if it's a block structure
                text_parts = []
                for item in value:
                    if isinstance(item, dict) and 'runs' in item:
                        for run in item.get('runs', []):
                            if isinstance(run, dict) and 'text' in run:
                                text_parts.append(str(run['text']))
                    elif isinstance(item, dict) and 'text' in item:
                        text_parts.append(str(item['text']))
                return ' '.join(text_parts) if text_parts else default
            # Otherwise, join list items as strings
            return ' '.join(str(v) for v in value)
        return str(value)
    
    # Replace placeholders with actual content (safely convert to strings)
    title = to_str(poster_info.get('title'), 'Poster Title')
    author = to_str(poster_info.get('author'), 'Author Name')
    institute = to_str(poster_info.get('institute'), 'Institute Name')
    
    # Escape LaTeX special characters
    title = title.replace("$","\\$").replace("&","\\&").replace("%","\\%").replace("_","\\_")
    author = author.replace("$","\\$").replace("&","\\&").replace("%","\\%").replace("_","\\_")
    institute = institute.replace("$","\\$").replace("&","\\&").replace("%","\\%").replace("_","\\_")
    
    code = code.replace('POSTER_TITLE_PLACEHOLDER', title)
    code = code.replace('POSTER_AUTHOR_PLACEHOLDER', author)
    code = code.replace('POSTER_INSTITUTE_PLACEHOLDER', institute)
    
    # Add sections as blocks in columns (3-column layout)
    # Distribute sections across 3 columns
    num_sections = len(sections)
    if num_sections > 0:
        sections_per_col = max(1, (num_sections + 2) // 3)  # Distribute across 3 columns
        
        # First column is already started in template, so start first section in it
        code += "\\begin{column}{\\colwidth}\n"
        
        for i, section in enumerate(sections):
            # Start new column if this is the first section in a new column (but not the very first)
            if i > 0 and i % sections_per_col == 0 and (i // sections_per_col) < 3:
                # Close previous column and add separator
                code += "\\end{column}\n"
                code += "\\separatorcolumn\n"
                code += "\\begin{column}{\\colwidth}\n"
            
            # Add section block
            code += generate_beamer_section_code(section, i, start_new_column=False)
        
        # Close last column
        code += "\\end{column}\n"
        code += "\\separatorcolumn\n"
    
    # Add figures (if any standalone figures, add them in a new column)
    # For now, figures are typically included within sections, but we can add standalone ones
    standalone_figures = [f for f in figures if f.get('standalone', False)]
    if standalone_figures:
        code += "\\begin{column}{\\colwidth}\n"
        for i, figure in enumerate(standalone_figures):
            code += generate_beamer_figure_code(figure, i, include_in_block=False)
        code += "\\end{column}\n"
        code += "\\separatorcolumn\n"
    
    # Close columns and frame
    code += "\\end{columns}\n"
    code += "\\end{frame}\n"
    
    # Close document
    code += '''
\\end{document}
'''
    
    return code

def save_beamer_code(code: str, output_path: str):
    """Save Beamer code to file."""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(code)

def compile_beamer_to_pdf(tex_path: str, output_dir: str = "."):
    """
    Compile Beamer .tex file to PDF using pdflatex.
    
    Args:
        tex_path: Path to .tex file
        output_dir: Output directory for PDF
    """
    import subprocess
    import os
    import shutil
    
    # Resolve absolute paths
    tex_path = os.path.abspath(tex_path)
    output_dir = os.path.abspath(output_dir)
    
    # Ensure output directory exists and is writable
    os.makedirs(output_dir, exist_ok=True)
    
    # Find pdflatex - check common locations and PATH
    pdflatex = shutil.which('pdflatex')
    if not pdflatex:
        # Try common macOS location
        if os.path.exists('/Library/TeX/texbin/pdflatex'):
            pdflatex = '/Library/TeX/texbin/pdflatex'
        else:
            # Try common Linux locations
            for path in ['/usr/bin/pdflatex', '/usr/local/bin/pdflatex']:
                if os.path.exists(path):
                    pdflatex = path
                    break
    
    if not pdflatex:
        print(f"❌ pdflatex not found. Please install LaTeX.")
        return False
    
    # Set up environment with TeX paths
    env = os.environ.copy()
    texbin_path = '/Library/TeX/texbin'
    if os.path.exists(texbin_path) and texbin_path not in env.get('PATH', ''):
        env['PATH'] = f"{texbin_path}:{env.get('PATH', '')}"
    
    tex_basename = os.path.basename(tex_path)
    timeout = 180  # Increased timeout for complex documents
    
    try:
        # First pass - use basename since we're running from output_dir
        result1 = subprocess.run(
            [pdflatex, '-interaction=nonstopmode', '-output-directory', output_dir, tex_basename],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=output_dir,
            env=env
        )
        
        # Check if PDF was created even if return code is non-zero
        pdf_path_check = os.path.join(output_dir, tex_basename.replace('.tex', '.pdf'))
        pdf_exists = os.path.exists(pdf_path_check) and os.path.getsize(pdf_path_check) > 0
        
        if result1.returncode != 0:
            if pdf_exists:
                # PDF was created despite errors (e.g., Unicode warnings)
                print(f"⚠️  First pass had errors (return code: {result1.returncode}) but PDF was created")
            else:
                print(f"❌ First pass failed (return code: {result1.returncode})")
                # Show error output
                if result1.stdout:
                    # Extract error messages from stdout
                    error_lines = [line for line in result1.stdout.split('\n') 
                                 if any(keyword in line.lower() for keyword in ['error', 'fatal', '!'])]
                    if error_lines:
                        print("   Errors:")
                        for line in error_lines[-10:]:  # Last 10 error lines
                            if line.strip():
                                print(f"   {line.strip()}")
            
            # If PDF wasn't created, return False
            if not pdf_exists:
                return False
        
        # Second pass
        result2 = subprocess.run(
            [pdflatex, '-interaction=nonstopmode', '-output-directory', output_dir, tex_basename],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=output_dir,
            env=env
        )
        
        if result2.returncode != 0:
            # Second pass errors are often OK if first pass succeeded
            pass
        
        # Check for PDF
        pdf_path = os.path.join(output_dir, tex_basename.replace('.tex', '.pdf'))
        if os.path.exists(pdf_path):
            pdf_size = os.path.getsize(pdf_path)
            if pdf_size > 0:
                print(f"Successfully compiled {tex_path} to PDF ({pdf_size:,} bytes)")
                return True
            else:
                print(f"❌ PDF file is empty (0 bytes)")
                return False
        else:
            print(f"❌ PDF file not found after compilation")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"Timeout while compiling {tex_path} (>{timeout} seconds)")
        print("   This might indicate missing LaTeX packages or a very complex document")
        return False
    except FileNotFoundError:
        print(f"❌ pdflatex command not found at: {pdflatex}")
        return False
    except Exception as e:
        print(f"Error compiling {tex_path}: {e}")
        return False

# Example usage functions
def convert_pptx_layout_to_beamer(pptx_layout_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert PowerPoint layout data to Beamer-compatible format.
    
    Args:
        pptx_layout_data: Layout data from PowerPoint generation
    """
    beamer_data = {
        'sections': [],
        'figures': [],
        'poster_info': {
            'title': 'Default Title',
            'author': 'Default Author', 
            'institute': 'Default Institute'
        }
    }
    
    # Convert text arrangements to sections
    if 'text_arrangement' in pptx_layout_data:
        for i, text_item in enumerate(pptx_layout_data['text_arrangement']):
            section = {
                'section_name': text_item.get('textbox_name', f'section_{i}'),
                'title': text_item.get('title', f'Section {i+1}'),
                'content': text_item.get('content', 'Content placeholder')
            }
            beamer_data['sections'].append(section)
    
    # Convert figure arrangements to figures
    if 'figure_arrangement' in pptx_layout_data:
        for i, figure_item in enumerate(pptx_layout_data['figure_arrangement']):
            figure = {
                'figure_name': figure_item.get('figure_name', f'figure_{i}'),
                'figure_path': figure_item.get('figure_path', ''),
                'width': figure_item.get('width', 10),
                'height': figure_item.get('height', 8),
                'title': figure_item.get('title', f'Figure {i+1}'),
                'caption': figure_item.get('caption', 'Figure caption')
            }
            beamer_data['figures'].append(figure)
    
    return beamer_data

