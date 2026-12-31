# Implement functionality to communicate with and handle peers

import struct
import random
import socket
import select

import udp_tracker  # remove later


class Peer():
    def __init__(self, ip, port, pId, pSock):
        self.connected      = pSock
        self.ip             = ip
        self.port           = port
        self.peer_id        = pId
        self.am_choking     = True
        self.am_interested  = False
        self.is_choking     = True
        self.is_interested  = False
        self.bitfield       = []
        self.peerSock       = pSock
    
        
class PeerMessage():
    msgNamemsgIdMap = {"keep-alive"     :-1,
                       "choke"          :0,
                       "unchoke"        :1,
                       "interested"     :2,
                       "not-interested" :3,
                       "have"           :4,
                       "bitfield"       :5,
                       "request"        :6,
                       "piece"          :7,
                       "cancel"         :8,
                       "port"           :9}

    msgIdFormatStrMap = {-1     :("I",0),
                         0      :("IB",1),
                         1      :("IB",1),
                         2      :("IB",1),
                         3      :("IB",1),
                         4      :("IBI",5),
                         6      :("IBIII",13),
                         8      :("IBIII",13),
                         9      :("IBH",3)}

    variableLenPayloadMap = {5:("IB", 1),
                             7:("IBHH", 9)}

    def __init__(self, msgName, *payload):
        try:
            if self.msgNamemsgIdMap[msgName] in [5, 7]:
                self.varLenMessage(msgName, *payload)
            else:
                self.fixedLenMessage(msgName, *payload)
            return self.packet
        except KeyError:
            print(f"\033[41m[*]\033[0mUnknown message type: {msgName}")


    def fixedLenMessage(self, messageName, *payload):
        messageId = self.msgNamemsgIdMap[messageName]
        formatStr = self.msgIdFormatStrMap[messageId][0]
        length    = self.msgIdFormatStrMap[messageId][1]
        try:
            if messageId >= 0:
                self.packet = struct.pack(">" + formatStr, length, messageId, *payload)
            else:
                self.packet = struct.pack(">" + self.msgIdFormatStrMap[-1][0], 1)
        except struct.error as e:
            print(f"\033[41m[*]\033[0m] Error: Could not pack message with fixed-length ({messageName})")
            print(f"\033[41m[*]\033[0m:::: {e}")

    def varLenMessage(self, messageName, *payload):
        {"bitfield":self.bitfield, "piece":self.piece}[messageName](*payload)


    def bitfield(self, bitfield):
        messageId = self.msgNamemsgIdMap["bitfield"]
        payloadLenTuple = self.variableLenPayloadMap[messageId]
        formatStr = ">" + payloadLenTuple[0] + str(len(bitfield)) + "s"
        try:
            self.packet = struct.pack(formatStr, payloadLenTuple[1] + len(bitfield), messageId, bitfield)
        except struct.error as e:
            print("\033[41m[*]\033[0m Error: Could not pack \'bitfield\' message.")
            print(f"\033[41m[*]\033[0m:::: {e}")
        

    def piece(self, index, begin, block):
        messageId = self.msgNamemsgIdMap["piece"]
        payloadLenTuple = self.variableLenPayloadMap[messageId]
        formatStr = ">" + payloadLenTuple[0] + str(len(block))+"s"
        try:
            self.packet = struct.pack(formatStr, payloadLenTuple[1] + len(block), messageId, index, begin, block)
        except struct.error as e:
            print("\033[41m[*]\033[0m Error: Could not pack \'piece\' message.")
            print(f"\033[41m[*]\033[0m:::: {e}")
        
class PeerManager():
    def __init__(self, own_id: bytes, infoHash: bytes):
        self.peers = []
        self.myID = own_id
        self.infoHash = infoHash

    def addPeer(self, ip, port, pId, pSock):
        self.peers.append(Peer(ip,port,pId, pSock))

    def getPeer(self, pId) -> Peer:
        for i in self.peers:
            if i.peer_id == pId:
                return i

    def getPeerI(self, i) -> Peer:
        return self.peers[i]

    def handshake(self, ip, port):
        VERIFYLEN = 48             # = 1 + 19 + 8 + 20 --> First 48 bytes of the handshake should be identical
        PSTR = b"Bittorrent Protocol"
        PSTRLEN = 19
        peerSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)   # Unique socket for communicating with this peer
        packet = struct.pack(">b19s" + 8*"x" + "20s20s", PSTRLEN, PSTR, self.infoHash, self.myID)
        peerSocket.connect((ip, port))
        peerSocket.send(packet)
        handShakeResp = peerSocket.recv(4096)
        if handShakeResp[:VERIFYLEN] == packet[:VERIFYLEN]:
            return peerSocket, handShakeResp[VERIFYLEN::]
        else:
            peerSocket.close()
            print(f"[*] Peer {handShakeResp[VERIFYLEN::].decode()} at {ip}:{port} sent incorrect handshake. Connection closed.")
            return None


    def connect(self, ip, port):
        handshakeResult = self.handshake(ip, port)
        if handshakeResult:
            pSock = handshakeResult[0]
            pId = handshakeResult[1].decode()
            self.addPeer(ip, port, pId, pSock)
            print(f"[*] Connected to peer {pId} at {ip}:{port}")

    def chokePeer(self, pId):
        ind = self.getPeer(pId)
        chokeMessage = PeerMessage("choke")
        self.peers[ind].am_choking = True



    # Rewrite?
    # def listenForIncoming(self):
    #     while True:
    #         readable, _, __ = select.select([self.recvSock], [], [], 1)
    #         if readable is self.recvSock:
    #             handler, addr = self.recvSock.accept()
    #             handler.setblocking(0)
    #             message = handler.recv(4096)
    #             yield message




if __name__ == "__main__":
    with open("info_hash.bin", "rb") as f:
        ihash = f.read()

    pm = PeerManager(b"1337", ihash)
    pm.connect(socket.gethostbyname(socket.gethostname()), 300)


    # _peer = Peer(socket.gethostbyname(socket.gethostname()), 300, 100)
    # _peer.connectHandshake(b"1337", ihash)


    # pm = PeerManager(b"100")
    # msgs = ["keep-alive","choke","unchoke","interested","not-interested","have","request","cancel","port"]
    # us = udp_tracker.udpScraper(("",0), b"", dict(), 0)
    # # print(us.hexToBinaryLossless(pm.handshake(ihash)))

    # print(us.hexToBinaryLossless(PeerMessage("request", 52, 0, 200).packet))