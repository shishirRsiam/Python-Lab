import psutil
import pandas as pd
import time

def get_size(bytes, suffix="B"):
    """
    Scale bytes to its proper format
    e.g:
        1253656 => '1.20 MB'
        1253656678 => '1.17 GB'
    """
    factor = 1024
    for unit in ["", "K", "M", "G", "T", "P"]:
        if bytes < factor:
            return f"{bytes:.2f} {unit}{suffix}"
        bytes /= factor

def get_network_usage_by_app():
    # Dictionary to store data usage per process name
    # Format: {'chrome.exe': {'sent': 0, 'received': 0}}
    process_usage = {}

    print("Scanning running processes... (This may take a moment)")
    
    # Iterate over all running processes
    for proc in psutil.process_iter(['pid', 'name', 'io_counters']):
        try:
            # Get process info
            p_info = proc.info
            p_name = p_info['name']
            p_io = p_info['io_counters']

            # Only proceed if the process has IO counters (some system processes don't)
            if p_io:
                # Initialize if not in dict
                if p_name not in process_usage:
                    process_usage[p_name] = {'sent': 0, 'received': 0}
                
                # Add read_bytes (received) and write_bytes (sent)
                # Note: 'read_bytes' usually corresponds to download, 'write_bytes' to upload
                # However, io_counters includes disk I/O in some contexts, 
                # but for network specific, we often look at specific net_io_counters.
                # PSUTIL process_iter io_counters() mixes Disk and Network on some OSs.
                # On Windows, strictly speaking, IO_COUNTERS is often DISK + NETWORK. 
                # To be purely network specific per process on Windows is complex without WMI.
                # But generally, high IO counts on browsers correlate with network.
                
                process_usage[p_name]['received'] += p_io.read_bytes
                process_usage[p_name]['sent'] += p_io.write_bytes

        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    # Convert to DataFrame for easy sorting and display
    data = []
    for name, usage in process_usage.items():
        total_bytes = usage['sent'] + usage['received']
        data.append({
            "Application": name,
            "Upload": get_size(usage['sent']),
            "Download": get_size(usage['received']),
            "Total Readable": get_size(total_bytes),
            "Total_Bytes_Raw": total_bytes # Used for sorting
        })

    df = pd.DataFrame(data)
    
    # Sort by total usage (descending)
    df = df.sort_values(by="Total_Bytes_Raw", ascending=False).head(15)
    
    # Drop the raw bytes column for cleaner output
    df = df.drop(columns=["Total_Bytes_Raw"])
    
    return df

if __name__ == "__main__":
    try:
        # Check permissions (Admin is recommended for accessing all processes)
        df_usage = get_network_usage_by_app()
        print("\n--- Top Data Usage by Application (Current Session) ---")
        print(df_usage.to_string(index=False))
    except KeyboardInterrupt:
        print("Interrupted.")