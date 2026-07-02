"""Utility functions."""



import re
import time
import shutil
import socket
import random
import string
import requests
import ipaddress
from requests.adapters import HTTPAdapter
import subprocess


def get_own_mac(interface):

  try:
    mac = open('/sys/class/net/' + str(interface) + '/address').readline()
  except:
    mac = "00:00:00:00:00:00"

  return mac[0:17]
  
  
def get_own_hostname():
    try:
        hostname_check = run_command('hostname')
        if isinstance(hostname_check,str):
            hostname_check = hostname_check.rstrip().strip()

        if isinstance(hostname_check,str) and hostname_check != "":
            return hostname_check
        else:
            if os.path.isfile('/boot/firmware/hostname.txt'):
                hostname_check = run_command('cat /boot/firmware/hostname.txt')
                if isinstance(hostname_check,str):
                    hostname_check = hostname_check.rstrip().strip()
                    if hostname_check != "":
                        return hostname_check
    except Exception as ex:
        print("\ncaught ERROR in get_own_hostname: ", ex)
    
    print("\nERROR: util: get_own_hostname: failed to find hostname, defaulting to 'candle'")
    return 'candle'

    """
    try:
        hostname = subprocess.check_output(['hostname'])
        hostname = hostname.decode("utf-8")
        hostname = hostname.replace("\n","")
        return hostname
    except Exception as ex:
        print("\ncaught ERROR while checking own hostname! Will default to 'candle'. Error was: " + str(ex) )
        return "candle"
    """


def get_own_ip():
    
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except:
        IP = None
    finally:
        s.close()
    return IP



def extract_mac(line):
    p = re.compile(r'(?:[0-9a-fA-F]:?){12}')
    new_macs_array = re.findall(p, line)
    if len(new_macs_array):
        return str(new_macs_array[0])
    else:
        return None
    


def extract_ip(line):
    #p = re.compile(r"((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)([ (\[]?(\.|dot)[ )\]]?(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)){3})")
    p = re.compile(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})')
    new_ips_array = re.findall(p, line)
    if len(new_ips_array):
        return str(new_ips_array[0])
    else:
        return None

def extract_ip6(line):
    ip6_addresses = re.findall(r'(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}|::(?:[0-9a-fA-F]{1,4}:){0,6}[0-9a-fA-F]{1,4}|[0-9a-fA-F]{1,4}::(?:[0-9a-fA-F]{1,4}:){0,5}[0-9a-fA-F]{1,4}', str(line))
    if len(ip6_addresses):
        if valid_ip6(str(ip6_addresses[0])):
            return str(ip6_addresses[0])
        elif len(ip6_addresses[0]) and valid_ip6(str(ip_addresses[0][0])):
            #print("extract_ip6: two layers deep")
            return str(ip6_addresses[0][0])
    return None

def extract_any_ip(line):
    ip4 = extract_ip(line)
    if ip4 == None:
        return extract_ip6(line)
    else:
        return ip4



def valid_ip(ip=None):
    valid = False
    if isinstance(ip,str):
        try:
            if ip.count('.') == 3 and \
                all(0 <= int(num) < 256 for num in ip.rstrip().split('.')) and \
                len(ip) < 16 and \
                all(num.isdigit() for num in ip.rstrip().split('.')):
                valid = True
        except Exception as ex:
            #print("error in valid_ip: " + str(ex))
            pass
            
    return valid

def valid_ip6(value):
    try:
        ipaddress.IPv6Address(value)
        return True
    except ValueError:
        return False
    return False

def valid_any_ip(value):
    valid_ip4 = valid_ip(value)
    if valid_ip4 == False:
        return valid_ip6(value)
    else:
        return True


def valid_mac(mac):
    if isinstance(mac,str):
        return mac.count(':') == 5 and \
            all(0 <= int(num, 16) < 256 for num in mac.rstrip().split(':')) and \
            not all(int(num, 16) == 255 for num in mac.rstrip().split(':'))
    else:
        return False


def is_a_number(s):
    """ Returns True is string is a number. """
    try:
        float(s)
        return True
    except ValueError:
        return False
    
    
def get_int_or_float(v):
    number_as_float = float(v)
    number_as_int = int(number_as_float)
    #print("number_as_float=" + str(number_as_float))
    #print("number_as_int=" + str(number_as_int))
    
    if round(v) != v:
        #print("vvvv float")
        return float( int( number_as_float * 100) / 100) 
    else:
        #print("vvvv int")
        return number_as_int
    
    if str(number_as_float) == str(number_as_int):
        #print("--int was same as float")
        return number_as_int
    else:
        #print("--int was NOT the same as float")
        #tamed_float = float( int(number_as_float * 100) / 100)
        
        return float( int( number_as_float * 100) / 100) 
        #return  float('%.2f' % number_as_float).rstrip('0').rstrip('.')
        #return  round(number_as_float,2)



def get_api_url(link_list):
    for link in link_list:
        #print("link item = " + str(link))
        if link['rel'] == 'property':
            return link['href']
    return None





  
def execute(cmd):
    popen = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    for stdout_line in iter(popen.stderr.readline, ""):
        yield stdout_line 
    popen.stderr.close()
    return_code = popen.wait()
    if return_code:
        raise subprocess.CalledProcessError(return_code, cmd)




def run_command(cmd, timeout_seconds=20):
    try:
        p = subprocess.run(cmd, timeout=timeout_seconds, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True, universal_newlines=True)

        if p.returncode == 0:
            return p.stdout # + '\n' + "Command success" #.decode('utf-8')
            #yield("Command success")
        else:
            if p.stderr:
                return "Error: " + str(p.stderr) # + '\n' + "Command failed"   #.decode('utf-8'))

    except Exception as ex:
        print("\ncaught error in run_command: "  + str(ex))




def run_command_with_lines(command):
    try:
        p = subprocess.Popen(command,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            shell=True)
        # Read stdout from subprocess until the buffer is empty !
        for bline in iter(p.stdout.readline, b''):
            line = bline.decode('utf-8') #decodedLine = lines.decode('ISO-8859-1')
            line = line.rstrip()
            if line: # Don't print blank lines
                yield line
                
        # This ensures the process has completed, AND sets the 'returncode' attr
        while p.poll() is None:                                                                                                                                        
            sleep(.1) #Don't waste CPU-cycles
        # Empty STDERR buffer
        err = p.stderr.read()
        if p.returncode == 0:
            yield("Command success")
            return True
        else:
            # The run_command() function is responsible for logging STDERR 
            if len(err) > 1:
                yield("Command failed with error: " + str(err.decode('utf-8')))
                return False
            yield("Command failed")
            return False
            #return False
    except Exception as ex:
        print("Error running shell command: " + str(ex))









def generate_random_string(length):
    letters = string.ascii_lowercase
    return ''.join(random.choice(letters) for i in range(length))





#
#  A quick scan of the network.
#
def arpa_detect_gateways(quick=True):
    command = "arp -a"
    gateway_list = []
    try:
        
        s = requests.Session()
        s.mount('http://', HTTPAdapter(max_retries=0))
        s.mount('https://', HTTPAdapter(max_retries=0))
        
        result = subprocess.run(command, shell=True, universal_newlines=True, stdout=subprocess.PIPE) #.decode())
        for line in result.stdout.split('\n'):
            #print(str(line))
            if len(line) > 10:
                
                if quick and "<incomplete>" in line:
                    #print("skipping incomplete ip")
                    continue
                    
                #print("--useable")
                #name = "?"

                try:
                    ip_address_list = re.findall(r'(?:\d{1,3}\.)+(?:\d{1,3})', str(line))
                    #print("ip_address_list = " + str(ip_address_list))
                    ip_address = str(ip_address_list[0])
                    if not valid_ip(ip_address):
                        continue
                        
                    #print("found valid IP address: " + str(ip_address))
                    try:
                        test_url_a = 'http://' + str(ip_address) + "/"
                        test_url_b = 'https://' + str(ip_address) + "/"
                        html = ""
                        try:
                            response = s.get(test_url_a, allow_redirects=True, timeout=1)
                            #print("http response: " + str(response.content.decode('utf-8')))
                            html += response.content.decode('utf-8').lower()
                        except Exception as ex:
                            #print("Error scanning network for gateway using http: " + str(ex))
                            
                            
                            try:
                                response = s.get(test_url_b, allow_redirects=True, timeout=1)
                                #print("https response: " + str(response.content.decode('utf-8')))
                                html += response.content.decode('utf-8').lower()
                            except Exception as ex:
                                #print("Error scanning network for gateway using https: " + str(ex))
                                pass
                            
                        if 'webthings' in html:
                            #print("arp: WebThings controller spotted at: " + str(ip_address))
                            #print(str(response.content.decode('utf-8')))
                            if ip_address not in gateway_list:
                                gateway_list.append(ip_address) #[ip_address] = "option"
                    
                    except Exception as ex:
                        print("Error: could not analyse IP from arp -a line: " + str(ex))
                        
                except Exception as ex:
                    print("no IP address in line: " + str(ex))
                    
               
                
    except Exception as ex:
        print("Arp -a error: " + str(ex))
        
    return gateway_list
    



def shell(command):
    #print("HOTSPOT SHELL COMMAND = " + str(command))
    shell_check = ""
    try:
        shell_check = subprocess.check_output(command, shell=True)
        shell_check = shell_check.decode("utf-8")
        shell_check = shell_check.strip()
    except:
        pass
    return shell_check 
        


def kill(command):
    check = ""
    try:
        search_command = "ps ax | grep \"" + command + "\" | grep -v grep"
        #print("hotspot: in kill, search_command = " + str(search_command))
        check = shell(search_command)
        #print("hotspot: check: " + str(check))

        if check != "":
            #print("hotspot: Process was already running. Cleaning it up.")

            old_pid = check.split(" ")[0]
            #print("- hotspot: old PID: " + str(old_pid))
            if old_pid != None:
                os.system("sudo kill " + old_pid)
                #print("- hotspot: old process has been asked to stop")
                time.sleep(1)
        

            
    except Exception as ex:
        pass
