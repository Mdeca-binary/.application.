import os
import math

from configurations.settings import DataBaseConfigurations


db_config = DataBaseConfigurations()

# DataBase Pool Connection
# implementing this to improve the performance in the application
# from making new connection from the database a gain and again.
class DataBasePoolConnection:
    
    def __init__(self):
        self.rps = db_config.RPS
        self.query_per_second = db_config.QUERY_SECONDS
        self.cpu_cores = db_config.CPU_CORES
        self.processes = db_config.PROCESS
    
    def choose_pool_size(self, headrooms=3):
        needed = math.ceil(self.query_per_second * self.rps * headrooms)
        ceiling = (self.cpu_cores * 2) + 1
        budget = min(needed, ceiling)
        pool_size = max(2, math.ceil(budget / self.processes))
        max_overflow = max(1, pool_size // 2)
        return pool_size, max_overflow
    