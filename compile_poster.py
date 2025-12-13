#!/usr/bin/env python3
"""
Compile the generated Beamer poster from tmp/ceg.tex
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def find_pdflatex():
    """Find pdflatex executable."""
    pdflatex = shutil.which('pdflatex')
    if pdflatex:
        return pdflatex
    
    if os.path.exists('/Library/TeX/texbin/pdflatex'):
        return '/Library/TeX/texbin/pdflatex'
    
    for path in ['/usr/bin/pdflatex', '/usr/local/bin/pdflatex']:
        if os.path.exists(path):
            return path
    
    return None


def compile_poster(tex_path, output_dir=None, timeout=180):
    """Compile a LaTeX file to PDF."""
    # Resolve absolute paths
    tex_path = os.path.abspath(tex_path)
    
    if output_dir is None:
        output_dir = os.path.dirname(tex_path)
    else:
        output_dir = os.path.abspath(output_dir)
    
    # Ensure output directory exists and is writable
    os.makedirs(output_dir, exist_ok=True)
    
    # Check write permissions
    test_file = os.path.join(output_dir, '.write_test')
    try:
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
    except Exception as e:
        print(f"❌ Cannot write to output directory: {output_dir}")
        print(f"   Error: {e}")
        return False
    
    pdflatex = find_pdflatex()
    if not pdflatex:
        print("❌ pdflatex not found")
        return False
    
    print(f"✅ Using pdflatex: {pdflatex}")
    print(f"📄 LaTeX file: {tex_path}")
    print(f"📁 Output directory: {output_dir}")
    
    if not os.path.exists(tex_path):
        print(f"❌ LaTeX file not found: {tex_path}")
        return False
    
    # Set up environment
    env = os.environ.copy()
    texbin_path = '/Library/TeX/texbin'
    if os.path.exists(texbin_path) and texbin_path not in env.get('PATH', ''):
        env['PATH'] = f"{texbin_path}:{env.get('PATH', '')}"
    
    tex_basename = os.path.basename(tex_path)
    
    # First pass
    print(f"\n🔨 Compiling (first pass, timeout={timeout}s)...")
    try:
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
                print(f"⚠️  First pass had errors (return code: {result1.returncode}) but PDF was created")
                print("   (This is often OK - LaTeX may report errors but still produce output)")
            else:
                print(f"❌ First pass failed (return code: {result1.returncode})")
                print("\n📋 STDOUT (last 1000 chars):")
                print(result1.stdout[-1000:] if len(result1.stdout) > 1000 else result1.stdout)
                print("\n📋 STDERR (last 1000 chars):")
                print(result1.stderr[-1000:] if len(result1.stderr) > 1000 else result1.stderr)
            
            # Check log file for errors
            log_path = os.path.join(output_dir, tex_basename.replace('.tex', '.log'))
            if os.path.exists(log_path):
                print("\n📋 Log file errors:")
                with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    # Find error lines
                    error_lines = []
                    for i, line in enumerate(lines):
                        if any(keyword in line.lower() for keyword in ['error', 'fatal', '!']):
                            # Include context around errors
                            start = max(0, i - 2)
                            end = min(len(lines), i + 3)
                            error_lines.extend(lines[start:end])
                    
                    if error_lines:
                        # Remove duplicates while preserving order
                        seen = set()
                        unique_lines = []
                        for line in error_lines:
                            if line not in seen:
                                seen.add(line)
                                unique_lines.append(line)
                        
                        for line in unique_lines[-50:]:  # Last 50 unique error-related lines
                            print(f"   {line.rstrip()}")
                    else:
                        print("   (No obvious errors found, showing last 50 lines)")
                        for line in lines[-50:]:
                            if line.strip():
                                print(f"   {line.rstrip()}")
            
            # If PDF was created despite errors, continue to second pass
            if not pdf_exists:
                return False
        
        print("✅ First pass completed")
        
    except subprocess.TimeoutExpired:
        print(f"❌ Compilation timed out after {timeout} seconds")
        print("   This might indicate:")
        print("   - Missing LaTeX packages")
        print("   - Infinite loop in LaTeX code")
        print("   - Very large/complex document")
        return False
    except Exception as e:
        print(f"❌ Compilation error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Second pass
    print(f"\n🔨 Compiling (second pass)...")
    try:
        result2 = subprocess.run(
            [pdflatex, '-interaction=nonstopmode', '-output-directory', output_dir, tex_basename],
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
        return False
    except Exception as e:
        print(f"⚠️  Second pass error: {e}")
    
    # Check for PDF
    pdf_path = os.path.join(output_dir, tex_basename.replace('.tex', '.pdf'))
    if os.path.exists(pdf_path):
        pdf_size = os.path.getsize(pdf_path)
        if pdf_size > 0:
            print(f"\n✅ PDF generated successfully!")
            print(f"   Location: {pdf_path}")
            print(f"   Size: {pdf_size:,} bytes ({pdf_size/1024:.1f} KB)")
            return True
        else:
            print("❌ PDF file is empty (0 bytes)")
            return False
    else:
        print("❌ PDF file not found")
        return False


def main():
    """Main function."""
    # Default to tmp/ceg.tex
    if len(sys.argv) > 1:
        tex_path = sys.argv[1]
    else:
        tex_path = os.path.join(os.path.dirname(__file__), 'tmp', 'ceg.tex')
    
    if not os.path.exists(tex_path):
        print(f"❌ LaTeX file not found: {tex_path}")
        print(f"\nUsage: {sys.argv[0]} [path_to_tex_file]")
        print(f"   Default: {tex_path}")
        return 1
    
    print("=" * 70)
    print("Beamer Poster Compilation")
    print("=" * 70)
    
    success = compile_poster(tex_path, timeout=180)
    
    if success:
        print("\n🎉 Compilation successful!")
        return 0
    else:
        print("\n⚠️  Compilation failed")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
