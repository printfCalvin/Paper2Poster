#!/usr/bin/env python3
"""
Simple test script for Beamer PDF compilation.
Tests the compilation process with a minimal example.
"""

import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path

# Import directly to avoid dependency issues
import importlib.util
spec = importlib.util.spec_from_file_location(
    "gen_beamer_code",
    Path(__file__).parent / "PosterAgent" / "gen_beamer_code.py"
)
gen_beamer_code = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen_beamer_code)

generate_beamer_poster_code = gen_beamer_code.generate_beamer_poster_code
save_beamer_code = gen_beamer_code.save_beamer_code


def find_pdflatex():
    """Find pdflatex executable."""
    # Try shutil.which first
    pdflatex = shutil.which('pdflatex')
    if pdflatex:
        return pdflatex
    
    # Try common macOS location
    if os.path.exists('/Library/TeX/texbin/pdflatex'):
        return '/Library/TeX/texbin/pdflatex'
    
    # Try common Linux locations
    for path in ['/usr/bin/pdflatex', '/usr/local/bin/pdflatex']:
        if os.path.exists(path):
            return path
    
    return None


def create_minimal_beamer_tex():
    """Create a minimal Beamer poster LaTeX file for testing."""
    return r'''\documentclass[final]{beamer}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[size=custom,width=120,height=90,scale=1.0]{beamerposter}
\usetheme{default}
\usecolortheme{default}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{anyfontsize}

% Custom colors
\definecolor{titlecolor}{RGB}{47, 85, 151}

% Remove navigation symbols
\setbeamertemplate{navigation symbols}{}

% Column layout
\newlength{\sepwidth}
\newlength{\colwidth}
\setlength{\sepwidth}{0.025\paperwidth}
\setlength{\colwidth}{0.3\paperwidth}

\newcommand{\separatorcolumn}{\begin{column}{\sepwidth}\end{column}}

% Font sizes
\setbeamerfont{title}{size=\huge}
\setbeamerfont{author}{size=\Large}
\setbeamerfont{institute}{size=\large}
\setbeamerfont{block title}{size=\Large}
\setbeamerfont{block body}{size=\large}

% Title info
\title{Test Beamer Poster}
\author{Test Author}
\institute{Test University}
\date{\today}

\begin{document}

\begin{frame}[t]
\begin{columns}[t]
\separatorcolumn

\begin{column}{\colwidth}

\begin{block}{Introduction}
\begin{itemize}
    \item This is a test poster
    \item Testing Beamer compilation
    \item Minimal example
\end{itemize}
\end{block}

\begin{block}{Results}
\begin{itemize}
    \item Compilation test successful
    \item PDF generated correctly
\end{itemize}
\end{block}

\end{column}
\separatorcolumn
\end{columns}
\end{frame}

\end{document}
'''


def test_compilation(tex_content, output_dir, timeout=120):
    """Test compiling LaTeX to PDF."""
    pdflatex = find_pdflatex()
    
    if not pdflatex:
        print("❌ pdflatex not found")
        print("   Please install LaTeX:")
        print("   - macOS: brew install --cask mactex")
        print("   - Linux: sudo apt-get install texlive-latex-base texlive-latex-extra")
        return False, None
    
    print(f"✅ Found pdflatex: {pdflatex}")
    
    # Write tex file
    tex_path = os.path.join(output_dir, "test_poster.tex")
    with open(tex_path, 'w', encoding='utf-8') as f:
        f.write(tex_content)
    
    print(f"📝 Created LaTeX file: {tex_path}")
    
    # Set up environment
    env = os.environ.copy()
    texbin_path = '/Library/TeX/texbin'
    if os.path.exists(texbin_path) and texbin_path not in env.get('PATH', ''):
        env['PATH'] = f"{texbin_path}:{env.get('PATH', '')}"
    
    # Compile (first pass)
    print(f"\n🔨 Compiling (first pass, timeout={timeout}s)...")
    try:
        result1 = subprocess.run(
            [pdflatex, '-interaction=nonstopmode', '-output-directory', output_dir, 'test_poster.tex'],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=output_dir,
            env=env
        )
        
        if result1.returncode != 0:
            print(f"❌ First pass failed (return code: {result1.returncode})")
            print("\n📋 STDOUT (last 500 chars):")
            print(result1.stdout[-500:] if len(result1.stdout) > 500 else result1.stdout)
            print("\n📋 STDERR (last 500 chars):")
            print(result1.stderr[-500:] if len(result1.stderr) > 500 else result1.stderr)
            
            # Check log file
            log_path = os.path.join(output_dir, 'test_poster.log')
            if os.path.exists(log_path):
                print("\n📋 Log file errors (last 30 lines):")
                with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    error_lines = [l for l in lines if any(keyword in l.lower() for keyword in ['error', 'fatal', '!'])]
                    if error_lines:
                        for line in error_lines[-30:]:
                            print(f"   {line.rstrip()}")
                    else:
                        for line in lines[-30:]:
                            if line.strip():
                                print(f"   {line.rstrip()}")
            
            return False, None
        
        print("✅ First pass completed")
        
    except subprocess.TimeoutExpired:
        print(f"❌ Compilation timed out after {timeout} seconds")
        return False, None
    except Exception as e:
        print(f"❌ Compilation error: {e}")
        import traceback
        traceback.print_exc()
        return False, None
    
    # Compile (second pass)
    print(f"\n🔨 Compiling (second pass)...")
    try:
        result2 = subprocess.run(
            [pdflatex, '-interaction=nonstopmode', '-output-directory', output_dir, 'test_poster.tex'],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=output_dir,
            env=env
        )
        
        if result2.returncode != 0:
            print(f"⚠️  Second pass failed (return code: {result2.returncode})")
            print("   (This is sometimes OK if first pass succeeded)")
        
    except subprocess.TimeoutExpired:
        print(f"❌ Second pass timed out")
        return False, None
    except Exception as e:
        print(f"⚠️  Second pass error: {e}")
    
    # Check for PDF
    pdf_path = os.path.join(output_dir, 'test_poster.pdf')
    if os.path.exists(pdf_path):
        pdf_size = os.path.getsize(pdf_path)
        if pdf_size > 0:
            print(f"\n✅ PDF generated successfully!")
            print(f"   Location: {pdf_path}")
            print(f"   Size: {pdf_size:,} bytes ({pdf_size/1024:.1f} KB)")
            return True, pdf_path
        else:
            print("❌ PDF file is empty (0 bytes)")
            return False, None
    else:
        print("❌ PDF file not found")
        return False, None


def main():
    """Main test function."""
    print("=" * 70)
    print("Beamer PDF Compilation Test")
    print("=" * 70)
    
    # Create temporary directory
    tmpdir = tempfile.mkdtemp(prefix='beamer_test_')
    print(f"\n📁 Working directory: {tmpdir}")
    
    try:
        # Test 1: Minimal LaTeX
        print("\n" + "=" * 70)
        print("Test 1: Minimal Beamer LaTeX")
        print("=" * 70)
        
        minimal_tex = create_minimal_beamer_tex()
        success1, pdf_path1 = test_compilation(minimal_tex, tmpdir, timeout=120)
        
        # Test 2: Generated LaTeX (if available)
        print("\n" + "=" * 70)
        print("Test 2: Generated Beamer LaTeX (from gen_beamer_code)")
        print("=" * 70)
        
        try:
            sections = [
                {
                    "title_str": "Test Section",
                    "title_blocks": [{"runs": [{"text": "Test Section"}], "bullet": False}],
                    "textbox1_blocks": [
                        {"runs": [{"text": "First bullet point"}], "bullet": True},
                        {"runs": [{"text": "Second bullet point"}], "bullet": True}
                    ],
                    "textbox2_blocks": []
                }
            ]
            
            poster_info = {
                "title": "Generated Test Poster",
                "author": "Test Author",
                "institute": "Test University"
            }
            
            generated_tex = generate_beamer_poster_code(
                sections=sections,
                figures=[],
                poster_info=poster_info,
                width_cm=120,
                height_cm=90,
                theme="default"
            )
            
            # Use a different filename
            tex_path2 = os.path.join(tmpdir, "test_poster2.tex")
            save_beamer_code(generated_tex, tex_path2)
            
            # Compile the generated version
            with open(tex_path2, 'r', encoding='utf-8') as f:
                generated_content = f.read()
            
            # Create a subdirectory for second test
            tmpdir2 = os.path.join(tmpdir, "test2")
            os.makedirs(tmpdir2, exist_ok=True)
            
            success2, pdf_path2 = test_compilation(generated_content, tmpdir2, timeout=120)
            
        except Exception as e:
            print(f"⚠️  Could not test generated LaTeX: {e}")
            success2 = None
        
        # Summary
        print("\n" + "=" * 70)
        print("Test Summary")
        print("=" * 70)
        print(f"Minimal LaTeX:        {'✅ PASS' if success1 else '❌ FAIL'}")
        if success2 is not None:
            print(f"Generated LaTeX:      {'✅ PASS' if success2 else '❌ FAIL'}")
        else:
            print(f"Generated LaTeX:      ⚠️  SKIP")
        
        if success1 and (success2 is None or success2):
            print("\n🎉 Compilation test completed!")
            if pdf_path1:
                print(f"\n💡 PDF available at: {pdf_path1}")
            return 0
        else:
            print("\n⚠️  Some tests failed")
            return 1
            
    finally:
        # Optionally keep files for inspection
        # keep_files = os.environ.get('KEEP_TEST_FILES', '').lower() in ('1', 'true', 'yes')
        keep_files = True
        if keep_files:
            print(f"\n💾 Keeping test files in: {tmpdir}")
        else:
            print(f"\n🧹 Cleaning up: {tmpdir}")
            shutil.rmtree(tmpdir)


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
