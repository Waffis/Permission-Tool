import subprocess
import re

# ======== SANITIZE ========
def sanitize_path(path):
    return re.sub(r"['\";`&|$(){}]", "", path)

def sanitize_name(name):
    return re.sub(r"[^\w\s\-.]", "", name)
# ==========================

def run_ps(command):
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE

    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
        capture_output=True,
        text=True,
        encoding="cp850",
        errors="replace",
        startupinfo=startupinfo,
        creationflags=subprocess.CREATE_NO_WINDOW
    )
    return result.stdout.strip().splitlines()


def show_floders(path):
    try:
        path = sanitize_path(path)
        ps_command = f"Get-ChildItem -LiteralPath '{path}' -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName"
        return run_ps(ps_command)
    except:
        return []

def get_groups(path):
    try:
        path = sanitize_path(path)
        ps_command = f"""
        (Get-Acl -LiteralPath '{path}').Access | 
        Where-Object {{ $_.IdentityReference -like '*\\*' }} | 
        Select-Object IdentityReference, FileSystemRights, IsInherited |
        ForEach-Object {{ "$($_.IdentityReference) |-> $($_.FileSystemRights) |-> $($_.IsInherited)" }}
        """
        result = run_ps(ps_command)
        cleaned = []
        for line in result:
            if "True" in line:
                line = line.replace("True", "Inherited 🔒")
            else:
                line = line.replace("False", "Direct ✅")
            cleaned.append(line)
        return cleaned
    except Exception as e:
        return [f"Error: {e}"]

def get_users(group):
    try:
        group = sanitize_name(group)
        ps_command = f"""
        Get-ADGroupMember -Identity '{group}' | 
        ForEach-Object {{ "$($_.name)|SAM|$($_.SamAccountName)" }}
        """
        return run_ps(ps_command)
    except Exception as e:
        return [f"Error: {e}"]

def add_user_to_group(group, username):
    try:
        group = sanitize_name(group)
        username = sanitize_name(username)
        ps_command = f"Add-ADGroupMember -Identity '{group}' -Members '{username}'"
        return run_ps(ps_command)
    except Exception as e:
        return f"Error: {e}"

def control_user(group, sam):
    try:
        group = sanitize_name(group)
        sam = sanitize_name(sam)
        ps_command = f"""
        $s=(Get-ADGroupMember -Identity "{group}").SamAccountName | Where-Object{{$_ -eq "{sam}"}}
        if ($s){{ Write-Output "gefunden" }}else{{ Write-Output "not" }}
        """
        return run_ps(ps_command)
    except Exception as e:
        return f"Error: {e}"

def remove_user_from_group(group, sam):
    try:
        group = sanitize_name(group)
        sam = sanitize_name(sam)
        ps_command = f"Remove-ADGroupMember -Identity '{group}' -Members '{sam}' -Confirm:$false"
        run_ps(ps_command)
        return True
    except Exception as e:
        return f"Error: {e}"
    
def show_all_groups():
    try:
        ps_command = f"Get-ADGroup -Filter * | Select-Object -ExpandProperty Name"
        result= run_ps(ps_command)
        return result
    except Exception as e:
        return f"Error: {e}"
    



def add_permission(path, group, permission):
    try:
        path = sanitize_path(path)
        group = sanitize_name(group)

        permission_map = {
            "Lesen":      "ReadAndExecute",
            "Schreiben":  "Write",
            "Ändern":     "Modify",
            "Vollzugriff":"FullControl"
        }

        perm_full = permission_map.get(permission)
        if not perm_full:
            return "Unknown Permission"

        ps_command = f'''
$acl = Get-Acl -LiteralPath "{path}"
$rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    "{group}",
    "{perm_full}",
    "ContainerInherit,ObjectInherit",
    "None",
    "Allow"
)
$acl.AddAccessRule($rule)
Set-Acl -LiteralPath "{path}" $acl
'''
        return run_ps(ps_command)

    except Exception as e:
        return f"Error: {e}"
    
    
    
    


