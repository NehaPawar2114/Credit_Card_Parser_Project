from fastapi import FastAPI, File, UploadFile       # type:ignore
from fastapi.middleware.cors import CORSMiddleware  # type:ignore
from fastapi.responses import JSONResponse          # type:ignore
import pdfplumber, uuid, shutil, re                  # type:ignore
from datetime import datetime
import tempfile
import os
from parser_engine import detect_issuer_and_parse 

app = FastAPI()

# Allow frontend on localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/parse")
async def parse_statement(file: UploadFile = File(...)):
    """
    Handles file upload, calls the PDF parsing logic, and returns the extracted data.
    """
    temp_path = None # Initialize temp_path outside try block
    try:
        # Read the file contents asynchronously
        contents = await file.read()

        # ✅ Create a temporary file (works cross-platform)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(contents)
            temp_path = tmp.name

        # ✅ Call your main parser
        data = detect_issuer_and_parse(temp_path)

        # ✅ Return response to frontend
        return JSONResponse(content={"success": True, "data": data})

    except Exception as e:
        # ✅ Handle errors gracefully
        print(f"Server-side parsing error: {e}")
        return JSONResponse(content={"success": False, "error": str(e)}, status_code=500)
    finally:
        # ✅ Clean up temp file in finally block to ensure it's always deleted
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


if __name__ == "__main__":
    import uvicorn                                  # type:ignore
    print("Starting FastAPI server on http://127.0.0.1:8000/")
    uvicorn.run(app, host="0.0.0.0", port=8000)