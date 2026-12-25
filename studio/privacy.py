import cv2,numpy as np

def private_frame(f,hands):
    # No full-resolution pixels copied into the recording, even on tracking loss.
    h,w=f.shape[:2]
    base=cv2.resize(f,(16,12),interpolation=cv2.INTER_AREA)
    base=cv2.GaussianBlur(base,(5,5),1.08)
    base=cv2.resize(base,(w,h),interpolation=cv2.INTER_CUBIC)
    base=cv2.convertScaleAbs(base,alpha=.85,beta=5)
    # Draw opaque hand silhouettes only from tracking coordinates.
    for side,score,p,x,y in hands:
        pts=np.array([(int(a*w),int(b*w)) for a,b,z in p],dtype=np.int32)
        width=max(5,int(np.linalg.norm(pts[5]-pts[17])*.22))
        color=(116,74,37) if side=='Right' else (108,78,67)
        cv2.fillConvexPoly(base,cv2.convexHull(pts[[0,1,2,5,9,13,17]]),color,cv2.LINE_AA)
        for k in (1,5,9,13,17):
            cv2.polylines(base,[pts[k:k+4]],False,color,width,cv2.LINE_AA)
            cv2.circle(base,tuple(pts[k+3]),width//2,color,-1,cv2.LINE_AA)
    return base
