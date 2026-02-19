from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from bson import ObjectId
import docx
import io
import re

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Helper function to convert ObjectId to string
def object_id_to_str(obj):
    if isinstance(obj, dict):
        return {k: object_id_to_str(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [object_id_to_str(item) for item in obj]
    elif isinstance(obj, ObjectId):
        return str(obj)
    return obj

# Pydantic Models
class Entry(BaseModel):
    title: str
    text: str
    type: str = "text"  # poem, ritual, text, etc.
    notes: Optional[str] = None

class Section(BaseModel):
    title: str
    entries: List[Entry] = []

class Work(BaseModel):
    name: str
    language: str
    sections: List[Section] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class WorkResponse(BaseModel):
    id: str
    name: str
    language: str
    sections_count: int
    created_at: datetime

class SectionResponse(BaseModel):
    title: str
    entries: List[Entry]

class WorkDetailResponse(BaseModel):
    id: str
    name: str
    language: str
    sections: List[SectionResponse]
    created_at: datetime

# Document Parser
def parse_docx(file_content: bytes) -> dict:
    """
    Parse .docx file and extract structured content
    Assumes:
    - Heading 1 = Work title and language (format: "Title - Language")
    - Heading 2 = Section titles
    - Heading 3 = Entry titles
    - Normal paragraphs = Entry content
    """
    doc = docx.Document(io.BytesIO(file_content))
    
    work_name = "Untitled Work"
    work_language = "Unknown"
    sections = []
    current_section = None
    current_entry = None
    
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
            
        style = para.style.name
        
        # Heading 1: Work title and language
        if 'Heading 1' in style:
            if ' - ' in text:
                parts = text.split(' - ', 1)
                work_name = parts[0].strip()
                work_language = parts[1].strip()
            else:
                work_name = text
        
        # Heading 2: Section title
        elif 'Heading 2' in style:
            # Save previous section
            if current_section and current_entry:
                current_section['entries'].append(current_entry)
                current_entry = None
            if current_section:
                sections.append(current_section)
            
            # Start new section
            current_section = {
                'title': text,
                'entries': []
            }
        
        # Heading 3: Entry title
        elif 'Heading 3' in style:
            # Save previous entry
            if current_entry:
                if current_section:
                    current_section['entries'].append(current_entry)
                else:
                    # Create default section if none exists
                    current_section = {'title': 'Main', 'entries': []}
                    
            # Start new entry
            current_entry = {
                'title': text,
                'text': '',
                'type': 'text',
                'notes': None
            }
        
        # Normal paragraph: Entry content
        else:
            if current_entry is not None:
                if current_entry['text']:
                    current_entry['text'] += '\n\n' + text
                else:
                    current_entry['text'] = text
            elif not current_section:
                # First content without headings - create default structure
                current_section = {'title': 'Main', 'entries': []}
                current_entry = {
                    'title': text[:50] + '...' if len(text) > 50 else text,
                    'text': text,
                    'type': 'text',
                    'notes': None
                }
    
    # Save last entry and section
    if current_entry and current_section:
        current_section['entries'].append(current_entry)
    if current_section:
        sections.append(current_section)
    
    return {
        'name': work_name,
        'language': work_language,
        'sections': sections
    }

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Book Content Platform API", "version": "1.0"}

@api_router.post("/works/upload", response_model=WorkResponse)
async def upload_work(file: UploadFile = File(...)):
    """Upload and parse a .docx file"""
    try:
        if not file.filename.endswith('.docx'):
            raise HTTPException(status_code=400, detail="Only .docx files are supported")
        
        # Read file content
        content = await file.read()
        
        # Parse document
        parsed_data = parse_docx(content)
        
        # Create work object
        work = Work(**parsed_data)
        work_dict = work.dict()
        
        # Insert into database
        result = await db.works.insert_one(work_dict)
        
        # Return response
        return WorkResponse(
            id=str(result.inserted_id),
            name=work.name,
            language=work.language,
            sections_count=len(work.sections),
            created_at=work.created_at
        )
        
    except Exception as e:
        logging.error(f"Error uploading file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@api_router.get("/works", response_model=List[WorkResponse])
async def get_works():
    """Get all works"""
    try:
        works = await db.works.find().sort("created_at", -1).to_list(1000)
        return [
            WorkResponse(
                id=str(work['_id']),
                name=work['name'],
                language=work['language'],
                sections_count=len(work.get('sections', [])),
                created_at=work['created_at']
            )
            for work in works
        ]
    except Exception as e:
        logging.error(f"Error fetching works: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/works/{work_id}", response_model=WorkDetailResponse)
async def get_work(work_id: str):
    """Get a specific work with all sections and entries"""
    try:
        # Validate ObjectId format
        try:
            obj_id = ObjectId(work_id)
        except Exception:
            raise HTTPException(status_code=404, detail="Work not found")
        
        work = await db.works.find_one({"_id": obj_id})
        if not work:
            raise HTTPException(status_code=404, detail="Work not found")
        
        return WorkDetailResponse(
            id=str(work['_id']),
            name=work['name'],
            language=work['language'],
            sections=[
                SectionResponse(
                    title=section['title'],
                    entries=[Entry(**entry) for entry in section.get('entries', [])]
                )
                for section in work.get('sections', [])
            ],
            created_at=work['created_at']
        )
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error fetching work: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/search")
async def search_content(q: str = Query(..., min_length=1)):
    """Search across all works, sections, and entries"""
    try:
        search_query = {"$regex": q, "$options": "i"}
        
        # Search in works
        works = await db.works.find({
            "$or": [
                {"name": search_query},
                {"language": search_query},
                {"sections.title": search_query},
                {"sections.entries.title": search_query},
                {"sections.entries.text": search_query}
            ]
        }).to_list(100)
        
        results = []
        for work in works:
            work_id = str(work['_id'])
            work_name = work['name']
            
            # Search in sections and entries
            for section in work.get('sections', []):
                section_title = section['title']
                
                for entry in section.get('entries', []):
                    # Check if entry matches search
                    if (q.lower() in entry['title'].lower() or 
                        q.lower() in entry['text'].lower()):
                        results.append({
                            'work_id': work_id,
                            'work_name': work_name,
                            'section_title': section_title,
                            'entry': entry
                        })
        
        return {"results": results, "count": len(results)}
        
    except Exception as e:
        logging.error(f"Error searching: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.delete("/works/{work_id}")
async def delete_work(work_id: str):
    """Delete a work"""
    try:
        # Validate ObjectId format
        try:
            obj_id = ObjectId(work_id)
        except Exception:
            raise HTTPException(status_code=404, detail="Work not found")
        
        result = await db.works.delete_one({"_id": obj_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Work not found")
        return {"message": "Work deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting work: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
