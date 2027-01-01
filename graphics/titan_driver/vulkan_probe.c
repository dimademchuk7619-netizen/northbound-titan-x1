#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { VkResult r=(x); if(r!=VK_SUCCESS){fprintf(stderr,"%s: %d\n",#x,r); exit(1);} } while(0)
int main(void){
 VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="TITAN R02",.apiVersion=VK_API_VERSION_1_2};
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
 VkInstance instance; CHECK(vkCreateInstance(&ci,0,&instance));
 uint32_t n=0; CHECK(vkEnumeratePhysicalDevices(instance,&n,0)); if(!n)return 1;
 VkPhysicalDevice *ds=calloc(n,sizeof(*ds)); CHECK(vkEnumeratePhysicalDevices(instance,&n,ds));
 VkPhysicalDevice selected=VK_NULL_HANDLE; uint32_t family=0; int best=-1;
 for(uint32_t i=0;i<n;i++){
 VkPhysicalDeviceProperties p; vkGetPhysicalDeviceProperties(ds[i],&p);
 uint32_t qn=0; vkGetPhysicalDeviceQueueFamilyProperties(ds[i],&qn,0);
 VkQueueFamilyProperties *qs=calloc(qn,sizeof(*qs)); vkGetPhysicalDeviceQueueFamilyProperties(ds[i],&qn,qs);
 int rank=p.deviceType==VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU?3:p.deviceType==VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU?2:0;
 for(uint32_t j=0;j<qn;j++)if(qs[j].queueCount && (qs[j].queueFlags&VK_QUEUE_GRAPHICS_BIT) && p.apiVersion>=VK_API_VERSION_1_2 && rank>best){selected=ds[i];family=j;best=rank;}
 free(qs);
 }
 free(ds); if(!selected)return 2;
 VkPhysicalDeviceProperties p; vkGetPhysicalDeviceProperties(selected,&p);
 printf("device=%s type=%d hardware_candidate=%d\n",p.deviceName,p.deviceType,best>=2);
 float priority=1; VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
 VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
 VkDevice d; CHECK(vkCreateDevice(selected,&di,0,&d)); VkQueue queue; vkGetDeviceQueue(d,family,0,&queue);
 VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=4096,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
 VkBuffer b; CHECK(vkCreateBuffer(d,&bi,0,&b)); VkMemoryRequirements req; vkGetBufferMemoryRequirements(d,b,&req);
 VkPhysicalDeviceMemoryProperties mp; vkGetPhysicalDeviceMemoryProperties(selected,&mp);
 uint32_t k; for(k=0;k<mp.memoryTypeCount;k++)if((req.memoryTypeBits&(1u<<k))&&(mp.memoryTypes[k].propertyFlags&(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))==(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))break;
 if(k==mp.memoryTypeCount)return 3;
 VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=k};
 VkDeviceMemory m; CHECK(vkAllocateMemory(d,&ai,0,&m)); CHECK(vkBindBufferMemory(d,b,m,0));
 VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
 VkCommandPool pool; CHECK(vkCreateCommandPool(d,&pi,0,&pool));
 VkCommandBufferAllocateInfo cai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
 VkCommandBuffer cmd; CHECK(vkAllocateCommandBuffers(d,&cai,&cmd));
 VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; CHECK(vkBeginCommandBuffer(cmd,&begin));
 vkCmdFillBuffer(cmd,b,0,4096,0x1234abcd);
 VkMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
 vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,0,0,0);
 CHECK(vkEndCommandBuffer(cmd)); VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
 CHECK(vkQueueSubmit(queue,1,&si,VK_NULL_HANDLE)); CHECK(vkQueueWaitIdle(queue));
 void *mapped; CHECK(vkMapMemory(d,m,0,4096,0,&mapped));
 for(unsigned i=0;i<1024;i++)if(((uint32_t*)mapped)[i]!=0x1234abcd)return 4;
 puts("PASS: 1024 verified words from Vulkan command execution");
 vkUnmapMemory(d,m);vkDestroyCommandPool(d,pool,0);vkDestroyBuffer(d,b,0);vkFreeMemory(d,m,0);vkDestroyDevice(d,0);vkDestroyInstance(instance,0);return 0;
}
