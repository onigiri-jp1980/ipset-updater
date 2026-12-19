from boto3 import Session, client
from os import environ
from pprint import pprint

def get_client(service: str, region: str, profile:str = None):
    return Session(profile_name=profile).client(
        service, 
        region_name=region)


class IPSet:
    client = get_client("wafv2", "ap-northeast-1")

    def __init__(self, 
      params: dict = None,
      name:str = None, 
      id:str = None,
      profile:str = None,
      lock_token:str = None,
      addresses:list[str] = None,
      region:str = "ap-northeast-1",
      scope:str = "REGIONAL"):
        self.client = get_client("wafv2", region, profile)
        if params is None:
            params = {}
        params.update({"region": region, "profile": profile})
        self.ip_set = self.client.get_ip_set(
            Name=name,
            Scope=scope,
            Id=id
        )["IPSet"]

    def __str__(self):
        return f"IPSet(name={self.name}, id={self.id}, scope={self.scope})"

    def get(self):
        return self.ip_set

    def update_ip_set(self, ips: list[str]):
        try:
            update = self.client.update_ip_set(Name=self.name,
            Addresses=ips,
                LockToken=self.lock_token)
        except self.client.exceptions.WAFNonexistentItemException as e:
            raise e

class IPSetManager:
    def __init__(self, region: str = "ap-northeast-1",
      scope: str = "REGIONAL",profile: str = 'default'):
        self.region = region
        self.scope = scope
        self.profile = profile
        self.client = get_client("wafv2", region, profile)
        self.ip_sets = self.load()

    def __str__(self):
        ip_sets = [ip_set["Name"] for ip_set in self.ip_sets]
        return f"IPSetManager(region={self.region}, scope={self.scope}, profile={self.profile}, ip_sets={ip_sets})"

    def load(self):
        ip_sets = []
        next_marker = ''
        while True:
            params = {
                "Scope": self.scope,
                "Limit": 100,
            }
            if next_marker != '':
                params["NextMarker"] = next_marker
            response = self.client.list_ip_sets(**params)
            ip_sets.extend(response.get("IPSets", []))
            next_marker = response.get("NextMarker")
            if next_marker is None or next_marker == '':
                break
        return ip_sets
    def get(self, name: str,as_object: bool = False):
        ip_set = next((ip_set for ip_set in self.ip_sets if ip_set["Name"] == name), None)
        if as_object:
            return IPSet(name=ip_set["Name"], 
                id=ip_set["Id"], scope=self.scope, region=self.region)
        return ip_set