# backend/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel
import uvicorn # Import uvicorn

# Define the request body structure
class URLItem(BaseModel):
    url: str

# Initialize FastAPI App
app = FastAPI()

# Configure CORS (Cross-Origin Resource Sharing)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow requests from any origin (adjust in production)
    allow_credentials=True,
    allow_methods=["*"], # Allow all methods (GET, POST, etc.)
    allow_headers=["*"], # Allow all headers
)

# Function to extract metadata
def extract_metadata(url: str):
    try:
        # Add http:// if missing for requests library
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status() # Raise an exception for bad status codes (4xx or 5xx)

        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract Title
        title = soup.find('title').string if soup.find('title') else 'No title found'

        # Extract Description
        description = soup.find('meta', attrs={'name': 'description'})
        description_content = description['content'] if description else 'No description found'

        # Extract Open Graph Image (og:image)
        og_image = soup.find('meta', property='og:image')
        image_url = og_image['content'] if og_image else None # Return None if not found

        return {
            "title": title.strip(),
            "description": description_content.strip(),
            "image_url": image_url
        }

    except requests.exceptions.RequestException as e:
        # Handle network errors, invalid URLs, timeouts, etc.
        raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {str(e)}")
    except Exception as e:
        # Handle other potential errors during parsing
        raise HTTPException(status_code=500, detail=f"Error extracting metadata: {str(e)}")

# Define the API endpoint
@app.post("/scrape")
async def scrape_url(item: URLItem):
    metadata = extract_metadata(item.url)
    return metadata

# Add a root endpoint for testing if the server is running
@app.get("/")
def read_root():
    return {"message": "Metadata Extractor API is running!"}

# --- This block allows running with `python main.py` ---
# In production, you would typically run: uvicorn main:app --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5000)
# --------------------------------------------------------