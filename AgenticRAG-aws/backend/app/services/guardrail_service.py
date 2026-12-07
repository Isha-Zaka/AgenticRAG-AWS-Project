import boto3

BLOCKED = 'This request cannot be processed under the configured safety policy.'

class Guardrails:
    def __init__(self, settings):
        self.id=settings.guardrail_id
        self.version=settings.guardrail_version
        self.client=boto3.client('bedrock-runtime',region_name=settings.aws_region)
    def allows(self,text,source):
        if not text: return True
        result=self.client.apply_guardrail(guardrailIdentifier=self.id,guardrailVersion=self.version,
            source=source,content=[{'text':{'text':text}}])
        return result['action']=='NONE'
