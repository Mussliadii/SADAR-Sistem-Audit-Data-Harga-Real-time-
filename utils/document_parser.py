"""
Document Parser Module
Extracts structured data from procurement documents using OCR
"""

import pytesseract
import cv2
import numpy as np
from PIL import Image
import pandas as pd
from pathlib import Path
import re


class ProcurementDocumentParser:
    """Parse procurement documents (PNG/PDF) and extract structured data"""
    
    def __init__(self, tesseract_path=None):
        """
        Initialize parser
        Args:
            tesseract_path: Path to tesseract executable (if not in PATH)
        """
        if tesseract_path:
            pytesseract.pytesseract.pytesseract_cmd = tesseract_path
    
    def preprocess_image(self, image_path):
        """
        Preprocess image for better OCR accuracy
        Args:
            image_path: Path to image file
        Returns:
            Preprocessed PIL Image
        """
        # Read image
        img = cv2.imread(str(image_path))
        if img is None:
            raise ValueError(f"Cannot read image: {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh, h=10)
        
        # Convert back to PIL for pytesseract
        return Image.fromarray(denoised)
    
    def extract_text_from_image(self, image_path):
        """
        Extract raw text from image using OCR
        Args:
            image_path: Path to image file
        Returns:
            Extracted text string
        """
        try:
            img = self.preprocess_image(image_path)
            text = pytesseract.image_to_string(img, lang='ind+eng')
            return text
        except Exception as e:
            print(f"Error extracting text from {image_path}: {e}")
            return ""
    
    def parse_procurement_line(self, line):
        """
        Parse a single line of procurement data
        Extract: item name, unit price, quantity, total amount
        
        Args:
            line: Text line from document
        Returns:
            Dict with parsed fields or None
        """
        # Remove extra whitespace
        line = line.strip()
        if not line or len(line) < 5:
            return None
        
        # Pattern: Item Name | Price | Qty | Total
        # Try to find numbers (prices and quantities)
        numbers = re.findall(r'[\d.,]+', line)
        
        if len(numbers) >= 2:
            try:
                # Assume format: Name ... Price ... Qty ... Total
                # Extract last few numbers
                item_name = re.sub(r'[\d.,\-]', '', line).strip()
                if item_name:
                    return {
                        'item_name': item_name,
                        'raw_line': line,
                        'numbers_found': numbers
                    }
            except:
                pass
        
        return None
    
    def extract_structured_data(self, image_path):
        """
        Extract structured procurement data from image
        Args:
            image_path: Path to image file
        Returns:
            DataFrame with parsed procurement data
        """
        text = self.extract_text_from_image(image_path)
        lines = text.split('\n')
        
        parsed_items = []
        document_id = Path(image_path).stem
        
        for line in lines:
            parsed = self.parse_procurement_line(line)
            if parsed:
                parsed['document_id'] = document_id
                parsed_items.append(parsed)
        
        df = pd.DataFrame(parsed_items)
        return df
    
    def batch_extract(self, folder_path):
        """
        Extract data from all images in a folder
        Args:
            folder_path: Path to folder containing images
        Returns:
            Combined DataFrame
        """
        folder = Path(folder_path)
        all_data = []
        
        for image_file in sorted(folder.glob('*.png')) + sorted(folder.glob('*.jpg')):
            print(f"Processing: {image_file.name}")
            try:
                df = self.extract_structured_data(image_file)
                all_data.append(df)
            except Exception as e:
                print(f"Error processing {image_file.name}: {e}")
        
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()


# Example usage
if __name__ == "__main__":
    parser = ProcurementDocumentParser()
    
    # Extract from single image
    image_path = "data/raw/sample.png"
    try:
        df = parser.extract_structured_data(image_path)
        print(df.head())
    except FileNotFoundError:
        print(f"Image not found: {image_path}")
