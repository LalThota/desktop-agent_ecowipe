import win32com.client

def explore_mtp():
    shell = win32com.client.Dispatch("Shell.Application")
    my_computer = shell.NameSpace(17)
    
    device = None
    if my_computer:
        for item in my_computer.Items():
            if item.Type == 'Mobile Phone' or "Y58 5G" in item.Name:
                device = item
                break
                
    if not device:
        print("No device found.")
        return
        
    print(f"Found device: {device.Name}")
    
    # Get the folder object for this device
    dev_folder = device.GetFolder
    if dev_folder:
        for child in dev_folder.Items():
            print(f"  [{child.Type}] {child.Name} (Path: {child.Path})")
            
            # Explore one level down (e.g., Internal Storage)
            if child.IsFolder:
                child_folder = child.GetFolder
                if child_folder:
                    count = 0
                    for subchild in child_folder.Items():
                        print(f"    - {subchild.Name}")
                        count += 1
                        if count > 3:
                            print("    - ...")
                            break

if __name__ == "__main__":
    explore_mtp()
