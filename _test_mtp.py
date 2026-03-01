import win32com.client

def list_mtp_devices():
    shell = win32com.client.Dispatch("Shell.Application")
    # 17 is ssfDRIVES (My Computer)
    my_computer = shell.NameSpace(17)
    
    mtp_devices = []
    if my_computer:
        for item in my_computer.Items():
            # Check if it's a portable device / MTP
            # Often they don't have a Path like 'C:\' or 'D:\' but instead a virtual path
            path = item.Path
            name = item.Name
            
            # If path is '::{20D04FE0-xxx...}' it's a virtual shell folder
            if path.startswith("::{") or "MTP" in name or "Portable" in item.Type:
                 mtp_devices.append((name, path, item.Type))
                 
    print("Detected MTP/Virtual devices:", mtp_devices)
    return mtp_devices

if __name__ == "__main__":
    list_mtp_devices()
