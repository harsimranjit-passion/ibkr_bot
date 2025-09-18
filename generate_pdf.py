#!/usr/bin/env python3
"""
PDF Generator for ICT Trading Bot Technical Overview
Converts the markdown technical overview to a professional PDF document
"""

import os
import sys
from pathlib import Path

def generate_pdf():
    """Generate PDF from markdown using various methods"""
    
    markdown_file = "ICT_Trading_Bot_Technical_Overview.md"
    pdf_file = "ICT_Trading_Bot_Technical_Overview.pdf"
    
    if not os.path.exists(markdown_file):
        print(f"Error: {markdown_file} not found!")
        return False
    
    print("Generating PDF from technical overview...")
    print(f"Input: {markdown_file}")
    print(f"Output: {pdf_file}")
    
    # Method 1: Try using markdown-pdf (if available)
    try:
        import markdown
        import pdfkit
        
        print("\nMethod 1: Using markdown + pdfkit...")
        
        # Read markdown file
        with open(markdown_file, 'r', encoding='utf-8') as f:
            markdown_content = f.read()
        
        # Convert markdown to HTML
        html = markdown.markdown(markdown_content, extensions=['tables', 'fenced_code'])
        
        # Add CSS styling for professional look
        html_with_style = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                h1 {{
                    color: #2c3e50;
                    border-bottom: 3px solid #3498db;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #34495e;
                    border-bottom: 2px solid #ecf0f1;
                    padding-bottom: 5px;
                }}
                h3 {{
                    color: #7f8c8d;
                }}
                code {{
                    background-color: #f8f9fa;
                    padding: 2px 4px;
                    border-radius: 3px;
                    font-family: 'Courier New', monospace;
                }}
                pre {{
                    background-color: #f8f9fa;
                    padding: 15px;
                    border-radius: 5px;
                    border-left: 4px solid #3498db;
                    overflow-x: auto;
                }}
                table {{
                    border-collapse: collapse;
                    width: 100%;
                    margin: 20px 0;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 12px;
                    text-align: left;
                }}
                th {{
                    background-color: #f2f2f2;
                    font-weight: bold;
                }}
                .page-break {{
                    page-break-before: always;
                }}
                @media print {{
                    body {{
                        margin: 0;
                        padding: 15px;
                    }}
                }}
            </style>
        </head>
        <body>
        {html}
        </body>
        </html>
        """
        
        # Configure PDF options
        options = {
            'page-size': 'A4',
            'margin-top': '0.75in',
            'margin-right': '0.75in',
            'margin-bottom': '0.75in',
            'margin-left': '0.75in',
            'encoding': "UTF-8",
            'no-outline': None,
            'enable-local-file-access': None
        }
        
        # Generate PDF
        pdfkit.from_string(html_with_style, pdf_file, options=options)
        print(f"✓ PDF generated successfully: {pdf_file}")
        return True
        
    except ImportError:
        print("pdfkit not available, trying alternative method...")
    except Exception as e:
        print(f"Error with pdfkit method: {e}")
    
    # Method 2: Try using weasyprint (if available)
    try:
        import markdown
        from weasyprint import HTML, CSS
        from weasyprint.text.fonts import FontConfiguration
        
        print("\nMethod 2: Using markdown + weasyprint...")
        
        # Read markdown file
        with open(markdown_file, 'r', encoding='utf-8') as f:
            markdown_content = f.read()
        
        # Convert markdown to HTML
        html = markdown.markdown(markdown_content, extensions=['tables', 'fenced_code'])
        
        # CSS for professional styling
        css_style = """
        @page {
            size: A4;
            margin: 1in;
        }
        body {
            font-family: 'Arial', sans-serif;
            line-height: 1.6;
            color: #333;
        }
        h1 {
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            page-break-before: auto;
        }
        h2 {
            color: #34495e;
            border-bottom: 2px solid #ecf0f1;
            padding-bottom: 5px;
            page-break-after: avoid;
        }
        h3 {
            color: #7f8c8d;
            page-break-after: avoid;
        }
        pre, code {
            background-color: #f8f9fa;
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
        }
        pre {
            padding: 15px;
            border-radius: 5px;
            border-left: 4px solid #3498db;
            page-break-inside: avoid;
        }
        table {
            border-collapse: collapse;
            width: 100%;
            margin: 20px 0;
            page-break-inside: avoid;
        }
        th, td {
            border: 1px solid #ddd;
            padding: 8px;
            text-align: left;
        }
        th {
            background-color: #f2f2f2;
            font-weight: bold;
        }
        """
        
        # Create HTML document
        html_doc = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>ICT Trading Bot Technical Overview</title>
        </head>
        <body>
        {html}
        </body>
        </html>
        """
        
        # Generate PDF
        font_config = FontConfiguration()
        html_obj = HTML(string=html_doc)
        css_obj = CSS(string=css_style, font_config=font_config)
        
        html_obj.write_pdf(pdf_file, stylesheets=[css_obj], font_config=font_config)
        print(f"✓ PDF generated successfully: {pdf_file}")
        return True
        
    except ImportError:
        print("weasyprint not available, trying alternative method...")
    except Exception as e:
        print(f"Error with weasyprint method: {e}")
    
    # Method 3: Simple HTML to PDF instructions
    print("\nMethod 3: Manual conversion instructions...")
    print("\nTo generate PDF manually:")
    print("1. Install a PDF converter:")
    print("   pip install pdfkit")
    print("   # OR")
    print("   pip install weasyprint")
    print()
    print("2. For pdfkit, also install wkhtmltopdf:")
    print("   # Windows: Download from https://wkhtmltopdf.org/downloads.html")
    print("   # macOS: brew install wkhtmltopdf")
    print("   # Linux: sudo apt-get install wkhtmltopdf")
    print()
    print("3. Run this script again")
    print()
    print("Alternative: Use online converters:")
    print("- https://www.markdowntopdf.com/")
    print("- https://md-to-pdf.fly.dev/")
    print("- Open the .md file in Typora and export to PDF")
    
    # Create a simple HTML version for manual conversion
    try:
        import markdown
        
        with open(markdown_file, 'r', encoding='utf-8') as f:
            markdown_content = f.read()
        
        html = markdown.markdown(markdown_content, extensions=['tables', 'fenced_code'])
        
        html_file = "ICT_Trading_Bot_Technical_Overview.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>ICT Trading Bot Technical Overview</title>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 40px; }}
                    h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; }}
                    h2 {{ color: #34495e; border-bottom: 2px solid #ecf0f1; }}
                    pre {{ background: #f8f9fa; padding: 15px; border-left: 4px solid #3498db; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; }}
                    th {{ background: #f2f2f2; }}
                </style>
            </head>
            <body>
            {html}
            </body>
            </html>
            """)
        
        print(f"✓ HTML version created: {html_file}")
        print("You can open this HTML file in a browser and print to PDF")
        return True
        
    except Exception as e:
        print(f"Error creating HTML version: {e}")
    
    return False

if __name__ == "__main__":
    success = generate_pdf()
    if success:
        print("\n✓ PDF generation completed successfully!")
    else:
        print("\n✗ PDF generation failed. Please follow the manual instructions above.")
