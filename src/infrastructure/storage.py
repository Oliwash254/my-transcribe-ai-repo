import os
from typing import BinaryIO

class StorageAdapter:
    def __init__(self):
        # We define a local directory relative to this file to store uploads
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.storage_dir = os.path.join(base_dir, "local_storage")
        os.makedirs(self.storage_dir, exist_ok=True)

    def upload_file(self, file_obj: BinaryIO, s3_key: str) -> bool:
        try:
            # Extract safe filename and build local destination path
            safe_filename = os.path.basename(s3_key)
            local_path = os.path.join(self.storage_dir, safe_filename)
            
            # Ensure we read from the beginning of the stream
            file_obj.seek(0)
            
            # Write file locally
            with open(local_path, "wb") as f:
                f.write(file_obj.read())
                
            print(f"[StorageAdapter] Successfully saved file locally to: {local_path}")
            return True
        except Exception as e:
            print(f"[StorageAdapter] Error writing file locally: {e}")
            return False

    def get_file_path(self, s3_key: str) -> str:
        # Returns the absolute local path to the file
        safe_filename = os.path.basename(s3_key)
        return os.path.join(self.storage_dir, safe_filename)
