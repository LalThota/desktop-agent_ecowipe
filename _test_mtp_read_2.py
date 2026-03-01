import win32com.client

def explore():
    shell = win32com.client.Dispatch("Shell.Application")
    computer = shell.NameSpace(17)
    for item in computer.Items():
        if "Y58" in item.Name or "MTP" in item.Name or item.Type == "Mobile Phone":
            print("Found:", item.Name)
            try:
                folder = item.GetFolder
                if folder:
                    for sub in folder.Items():
                        print("  ->", sub.Name, sub.Path)
            except Exception as e:
                print("Error:", e)

if __name__ == "__main__":
    explore()
