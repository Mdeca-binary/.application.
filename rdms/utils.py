from sqlalchemy import create_engine

from configurations.settings import DataBaseConfigurations


# INITIATE DATABASE CONFIGURATIONS
db_configurations = DataBaseConfigurations()

# INITIATE SQLALCHEMY ENGINE
engine = create_engine(
    
)