// A response must cover every field read by a view. Commands must satisfy the wire types.
import type * as API from "./contracts"
import type * as Client from "./api"
type Covers<A, B extends A> = B
export type Sessions = Covers<Client.Session, API.User>
export type Cases = Covers<Client.Case, API.Delivery>
export type Warnings = Covers<Client.Risk, API.Risk>
export type Reports = Covers<API.Report, Client.Report>
export type Help = Covers<API.Question, {question:string,action:Client.ChatAction}>
export type Actions = Covers<API.Command, {action:Client.Action,text:string,rev:number}>
