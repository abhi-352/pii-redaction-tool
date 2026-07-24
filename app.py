import os
import shutil
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from redactor import PIIRedactor
from evaluate import evaluate_redactor

app = FastAPI(title="PII Redaction Tool Dashboard")

# Paths
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_root():
    return FileResponse("templates/index.html")

@app.post("/api/redact")
async def redact_file(file: UploadFile = File(...)):
    # Validate file format
    if not file.filename.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only Word documents (.docx) are supported.")
    
    file_id = str(uuid.uuid4())
    input_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
    output_filename = f"redacted_{file.filename}"
    output_path = os.path.join(OUTPUT_DIR, f"{file_id}_{output_filename}")
    
    try:
        # Save uploaded file
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Run Redactor
        redactor = PIIRedactor()
        mappings, stats = redactor.run_redaction(input_path, output_path)
        
        # Prepare detailed list of redacted items for the frontend mapping table
        redacted_items = []
        for category, cat_map in mappings.items():
            for orig, fake in cat_map.items():
                # Avoid short or empty keys
                if len(orig.strip()) > 1:
                    redacted_items.append({
                        "category": category,
                        "original": orig,
                        "redacted": fake
                    })
        
        return JSONResponse(content={
            "success": True,
            "filename": output_filename,
            "download_url": f"/api/download/{file_id}_{output_filename}",
            "stats": stats,
            "redacted_items": redacted_items
        })
        
    except Exception as e:
        # Clean up files if error occurs
        if os.path.exists(input_path):
            os.remove(input_path)
        raise HTTPException(status_code=500, detail=f"Redaction failed: {str(e)}")

@app.get("/api/evaluate")
def run_evaluation():
    try:
        accuracy, precision, recall, f1, details = evaluate_redactor()
        return {
            "success": True,
            "metrics": {
                "accuracy": accuracy,
                "precision": precision,
                "recall": recall,
                "f1_score": f1
            },
            "details": details
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")

@app.get("/api/download/{filename}")
def download_file(filename: str):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
        
    # Return file with original name (strip uuid prefix)
    original_name = "_".join(filename.split("_")[1:])
    return FileResponse(
        file_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=original_name
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
