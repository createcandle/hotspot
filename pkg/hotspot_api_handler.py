"""Hotspot API handler."""

import os
import sys
import re
import json
import copy
import time
from time import sleep
#import socket
from signal import SIGHUP
import requests
import subprocess
#import threading

#from .util import valid_ip, arpa_detect_gateways

#from datetime import datetime,timedelta
#from dateutil import tz
#from dateutil.parser import *

try:
    from gateway_addon import APIHandler, APIResponse
    #print("succesfully loaded APIHandler and APIResponse from gateway_addon")
except:
    print("Import APIHandler and APIResponse from gateway_addon failed. Use at least WebThings Gateway version 0.10")
    sys.exit(1)



class HotspotAPIHandler(APIHandler):
    """Hotspot API handler."""

    def __init__(self, adapter, verbose=False):
        """Initialize the object."""
        #print("INSIDE API HANDLER INIT")
        
        self.adapter = adapter
        #self.addon_name = 'hootspot-handler'
        self.DEBUG = self.adapter.DEBUG

            
        # Intiate extension addon API handler
        try:
            manifest_fname = os.path.join(
                os.path.dirname(__file__),
                '..',
                'manifest.json'
            )

            with open(manifest_fname, 'rt') as f:
                manifest = json.load(f)

            #print("manifest id in hotspot handler: " + str(manifest['id']))
            APIHandler.__init__(self, manifest['id'])
            self.manager_proxy.add_api_handler(self)
            

            if self.DEBUG:
                print("self.manager_proxy = " + str(self.manager_proxy))
                print("Created new API HANDLER: " + str(manifest['id']))
        
        except Exception as e:
            print("Hotspot ApiHandler: Failed to init UX extension API handler: " + str(e))

        
        

#
#  HANDLE REQUEST
#

    def handle_request(self, request):
        """
        Handle a new API request for this handler.

        request -- APIRequest object
        """
        if self.DEBUG:
            print("> > >  REQUEST < < <")
            print("> request.method: ", request.method)
            
        try:
        
            if request.method != 'POST':
                if self.DEBUG:
                    print("- was not a POST request, ignoring")
                return APIResponse(status=404)
            
            if request.path == '/ajax':
                
                action = str(request.body['action'])    
                if self.DEBUG:
                    print("ajax action = " + str(action))
                
                
                if action == 'init':
                    if self.DEBUG:
                        print('ajax handling init')
                        print("self.adapter.persistent_data = " + str(self.adapter.persistent_data))
                        
                    self.adapter.check_if_still_using_default_password()
                        
                    hotspot_enabled = False
                    if os.path.isfile(str(self.adapter.boot_path) + '/candle_hotspot.txt'):
                        hotspot_enabled = True
                    self.hotspot_enabled = hotspot_enabled
                    
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state': True, 
                                          'message':'initialization complete', 
                                          'ssid':self.adapter.ssid, 
                                          'password':self.adapter.hotspot_password, 
                                          'still_using_default_password':self.adapter.still_using_default_password,
                                          'cable_needed':self.adapter.cable_needed, 
                                          'nmcli_installed':self.adapter.nmcli_installed,
                                          'hostapd_installed':self.adapter.hostapd_installed,
                                          'hotspot_enabled':self.hotspot_enabled,
                                          'debug':self.adapter.DEBUG
                                          }),
                    )
                    
                
                elif action == 'latest':
                    if self.DEBUG:
                        print('ajax handling latest')
                    #print("self.persistent_data = " + str(self.persistent_data))
                    filtered_animals = {}
                    try:
                        filtered_animals = self.filter_animals()
                    except:
                        if self.DEBUG:
                            print("Error while filtering animals")
                    
                    if self.DEBUG:
                        print("self.adapter.seconds = " + str(self.adapter.seconds))
                    
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':True, 
                                          'message':'updated data received', 
                                          'animals':filtered_animals, 
                                          'master_blocklist':self.adapter.persistent_data['master_blocklist'], 
                                          'seconds':self.adapter.seconds,
                                          'protected_animals_count':self.adapter.protected_animals_count
                                          }),
                    )
                    
                    
                elif action == 'abort':
                    if self.DEBUG:
                        print('ajax handling abort')
                    #print("self.persistent_data = " + str(self.persistent_data))
                    self.adapter.allow_launch = False
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':True, 
                                          'message':'launch has been aborted' 
                                          }),
                    )
                    
                    
                elif action == 'launch':
                    if self.DEBUG:
                        print('ajax handling abort')
                    #print("self.persistent_data = " + str(self.persistent_data))
                    self.adapter.allow_launch = True
                    self.adapter.seconds = 89
                    
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state' : True, 
                                          'message':'launching...' 
                                          }),
                    )
                    
                    
                elif action == 'delete' or action == 'clear':
                    if self.DEBUG:
                        print('ajax handling delete')
                    #print("self.persistent_data = " + str(self.persistent_data))
                    mac = str(request.body['mac'])
                    state = False
                    try:
                        #self.adapter.persistent_data['animals'].pop(mac);
                        self.adapter.persistent_data['animals'][mac]['requests'] = []
                        self.adapter.persistent_data['animals'][mac]['domains'] = {}
                        self.adapter.persistent_data['animals'][mac]['delete_timestamp'] = time.time()
                        state = True
                        self.adapter.save_persistent_data()
                    except Exception as ex:
                        print("failed to delete item from dictionary")
                    
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':state,
                                          'message':'Connections record was reset'
                                          }),
                    )
                    
                    
                elif action == 'set_permission':
                    mac = str(request.body['mac'])
                    domain = str(request.body['domain'])
                    permission = str(request.body['permission'])
                    if self.DEBUG:
                        print("permission = " + permission)
                        print("permission domain = " + domain)
                        print("permission mac = " + mac)
                    self.adapter.persistent_data['animals'][mac]['domains'][domain]['permission'] = permission
                    
                    # The blocklist applies to all devices
                    for device in list(self.adapter.persistent_data['animals'].values()):
                        if domain in device.get('domains', {}):
                            device['domains'][domain]['permission'] = permission
                    if permission == 'allowed' and domain in self.adapter.persistent_data['master_blocklist']:
                        if self.DEBUG:
                            print("- should remove domain from blocklist")
                        self.adapter.persistent_data['master_blocklist'].remove(domain)
                        self.adapter.update_dnsmasq()
                        
                        if self.adapter.dnsmasq_pid != None and self.adapter.nmcli_installed == False and self.adapter.hostapd_installed == True:
                            if self.DEBUG:
                                print("sending sighup to " + str(self.adapter.dnsmasq_pid))
                            #os.kill(self.adapter.dnsmasq_pid, SIGHUP)
                            #os.system("sudo kill -SIGHUP " + str(self.adapter.dnsmasq_pid))
                            os.system("sudo kill -s HUP " + str(self.adapter.dnsmasq_pid))
                            # sudo kill -s HUP $pid
                        
                    if permission == 'blocked' and domain not in self.adapter.persistent_data['master_blocklist']:
                        if self.DEBUG:
                            print("- should add domain to blocklist")
                        self.adapter.persistent_data['master_blocklist'].append(domain)
                        self.adapter.update_dnsmasq()
                        
                    self.adapter.save_persistent_data()
                    
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':True, 
                                          'message':'permission was changed',
                                          'animals':self.adapter.persistent_data['animals']
                                          }),
                    )
                    
                    
                elif action == 'remove_from_master_blocklist':
                    domain = str(request.body['domain'])
                    if domain in self.adapter.persistent_data['master_blocklist']:
                        self.adapter.persistent_data['master_blocklist'].remove(domain)
                    for device in list(self.adapter.persistent_data['animals'].values()):
                        if domain in device.get('domains', {}):
                            device['domains'][domain]['permission'] = 'allowed'
                    #print("self.persistent_data['thing_settings'] = " + str(self.persistent_data['thing_settings'])) 
                    self.adapter.update_dnsmasq()
                    self.adapter.save_persistent_data()
                     
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':True, 
                                          'message':'domain removed succesfully'
                                          }),
                    )
                    
                    
                elif action == 'add_to_master_blocklist':
                    if request.body['domain'] not in self.adapter.persistent_data['master_blocklist']:
                        self.adapter.persistent_data['master_blocklist'].append(request.body['domain'])
                    #print("self.persistent_data['thing_settings'] = " + str(self.persistent_data['thing_settings'])) 
                    self.adapter.update_dnsmasq()
                    self.adapter.save_persistent_data()
                     
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':True, 
                                          'message':'settings saved succesfully'
                                          }),
                    )
                    
                    
                elif action == 'get_hotspot_password':
                    state = False
                    current_hotspot_password = 'Error loading password'
                    try:
                        if os.path.exists(self.adapter.candle_hotspot_password_file_path):
                            with open(self.adapter.candle_hotspot_password_file_path, "r") as file:
                                current_hotspot_password = str(file.read()).rstrip()
                                state = True
                    except Exception as ex:
                        print("get_hotspot_password: caught error reading current hotspot password from file: " + str(ex))
                        
                    return APIResponse(
                      status=200,
                      content_type='application/json',
                      content=json.dumps({'state':state,'value':current_hotspot_password}),
                    )
                    
                else:
                    return APIResponse(status=404)
                    
            else:
                return APIResponse(status=404)
                
        except Exception as e:
            print("Failed to handle UX extension API request: " + str(e))
            return APIResponse(
              status=500,
              content_type='application/json',
              content=json.dumps("API Error"),
            )


    #
    #  This removes privacy sensitive data before it's sent over the network. 
    #              E.g. detect any normal computers and filter those out.
    #
    def filter_animals(self):
        #print("in filtering animals")
        #raw_animals = {}
        #animals_to_remove = []
        #old_animals = dict(self.adapter.persistent_data['animals'])
        new_animals = copy.deepcopy(self.adapter.persistent_data['animals'])
        #print("old animals:")
        #print(str(old_animals))
        
        try:
            #raw_animals = self.adapter.persistent_data['animals']
            #print("raw animals = " + str(raw_animals))
            #print("will loop over animals:")
            skipped_count = 0
            for animal in new_animals.copy():
                #print("animal: " + str(animal))
                if 'domains' in new_animals[animal]:
                    animal_count = len(new_animals[animal]['domains'].keys())
                    #print("animal count = " + str(animal_count))
                    if animal_count > 30:
                        if self.DEBUG:
                            print("removing device with a lot of domains for privacy reasons: " + str(animal))
                        #del new_animals[animal]['domains']
                        #del new_animals[animal]['requests']
                        new_animals[animal]['domains'] = {}
                        new_animals[animal]['requests'] = []
                        new_animals[animal]['protected'] = True
                        skipped_count += 1
                    
                        
            self.adapter.protected_animals_count = skipped_count
        
        except Exception as ex:
            if self.DEBUG:
                print("Error while filtering out privacy sensitive data: " + str(ex))
            return {"error":"Error while doing privacy filtering: "  + str(ex) }
        


        # TODO DEBUG TEMPORARY
        #return self.adapter.persistent_data['animals']
        return new_animals
        
        
        

        
        
