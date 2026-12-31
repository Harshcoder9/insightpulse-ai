
from audio import process_input
from transcriber import transcribe_all_detailed

# Apni audio file ka path
audio_path = r"D:\GenAI\downloads\What’s harness engineering ｜ future of 2027 [JAaOd612uPg].wav"

# Step 1: Audio ko chunks mein convert karo
chunks = process_input(audio_path)

# Step 2: Detailed transcription
result = transcribe_all_detailed(
    chunks,
    language="english"
)

# Step 3: Print transcript
# print("\nFULL TRANSCRIPT:")
# print(result["text"])

# Step 4: Print timestamps
print("\nSEGMENTS:")

for segment in result["segments"][:10]:
    print(segment)

print("\nTOTAL CHUNKS:", len(chunks))

for i, segment in enumerate(result["segments"]):
    if segment["start"] >= 600:
        print("SECOND CHUNK SEGMENT:", segment)
        break
