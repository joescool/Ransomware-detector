# library to interact with Ubuntu,
import os
# the name of the folder that will be created 
folder_name = "Honeyfolder"
# a function to make directories 
os.makedirs(folder_name, exist_ok=True)

# a python list Loop through the extensions 
for ext in [".txt", ".docx"]:
    # for each extension create file from 1 to 10
    for i in range(1, 11):
        # the names for the files 
        file_name = f"sensitive_file_{i}{ext}"
        # join the files and the folder
        file_path = os.path.join(folder_name, file_name)
        # open the files and write on them
        with open(file_path, "w") as f:
            f.write(f"This is bait data for {ext} file number {i}.")
# output text to the terminal screen
print(f"Successfully created 10 txt files and 10 docx files in {folder_name}!")
