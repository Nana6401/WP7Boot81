class Device:
 def __init__(self,clock):self.clock=clock;self.reads=0;self.writes=[];self.value=0x1234;self.root=None
 def read(self,u,offset,size,data):self.reads+=1;return self.value^self.clock.now()
 def write(self,u,offset,size,value,data):self.writes.append(value);self.value=value
