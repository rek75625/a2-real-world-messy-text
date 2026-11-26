from typing import Optional
from pydantic import BaseModel, Field

class Extracted(BaseModel):
    job_title: str = Field(description="The title of the job role")
    company_name: Optional[str] = Field(default=None, description="Name of the hiring company")
    location: Optional[str] = Field(default=None, description="City, state, or 'Remote'")
    salary_range: Optional[float] = Field(default=None, description="Compensation details if mentioned")
    emp_type: Optional[str] = Field(default=None, description="e.g., Full-time, Part-time, Contract")
    email_address: Optional[str] = Field(default=None, description="Email address for applications")
